from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session
from pydantic import BaseModel
from typing import Optional, List, Dict, Any
from datetime import datetime, timezone
import random
from backend.app.core.database import get_db
from backend.app.models.site_visit import SiteVisit
from backend.app.models.customer import Customer, CustomerTimelineActivity
from backend.app.models.property import Project, PropertyUnit
from backend.app.models.organization import User
from backend.app.services.workflow_service import WorkflowExecutionService, AuditLoggingService

router = APIRouter(prefix="/site-visits", tags=["Site Visit Management"])

class SiteVisitCreateRequest(BaseModel):
    customer_id: str
    project_id: str
    preferred_unit_id: Optional[str] = None
    assigned_agent_id: Optional[str] = None
    scheduled_date: datetime
    pickup_required: bool = False
    pickup_address: str = ""
    visitors_count: int = 2
    agent_notes: str = ""

class SiteVisitFeedbackRequest(BaseModel):
    status: str = "COMPLETED" # COMPLETED, CANCELLED, NO_SHOW
    feedback_rating: Optional[int] = 5 # 1-5
    customer_interest_level: Optional[str] = "VERY_HIGH" # VERY_HIGH, HIGH, MODERATE, LOW, NOT_INTERESTED
    feedback_notes: str = ""
    agent_notes: str = ""
    next_action: str = "ISSUE_QUOTATION"

@router.get("")
def list_site_visits(
    status: Optional[str] = None,
    agent_id: Optional[str] = None,
    project_id: Optional[str] = None,
    customer_id: Optional[str] = None,
    db: Session = Depends(get_db)
):
    query = db.query(SiteVisit)
    if status:
        query = query.filter(SiteVisit.status == status)
    if agent_id:
        query = query.filter(SiteVisit.assigned_agent_id == agent_id)
    if project_id:
        query = query.filter(SiteVisit.project_id == project_id)
    if customer_id:
        query = query.filter(SiteVisit.customer_id == customer_id)

    visits = query.order_by(SiteVisit.scheduled_date.desc()).all()
    customers_map = {c.id: f"{c.first_name} {c.last_name}".strip() for c in db.query(Customer).all()}
    projects_map = {p.id: p.name for p in db.query(Project).all()}
    units_map = {u.id: u.unit_number for u in db.query(PropertyUnit).all()}
    users_map = {u.id: u.full_name for u in db.query(User).all()}

    return [{
        "id": v.id,
        "visit_number": v.visit_number,
        "customer_id": v.customer_id,
        "customer_name": customers_map.get(v.customer_id, "Customer"),
        "project_id": v.project_id,
        "project_name": projects_map.get(v.project_id, "Project"),
        "preferred_unit_id": v.preferred_unit_id,
        "preferred_unit_number": units_map.get(v.preferred_unit_id, "N/A"),
        "assigned_agent_id": v.assigned_agent_id,
        "assigned_agent_name": users_map.get(v.assigned_agent_id, "Unassigned"),
        "scheduled_date": v.scheduled_date.isoformat() if v.scheduled_date else None,
        "pickup_required": v.pickup_required,
        "pickup_address": v.pickup_address,
        "visitors_count": v.visitors_count,
        "status": v.status,
        "feedback_rating": v.feedback_rating,
        "customer_interest_level": v.customer_interest_level,
        "feedback_notes": v.feedback_notes,
        "agent_notes": v.agent_notes,
        "next_action": v.next_action,
        "created_at": v.created_at.isoformat() if v.created_at else None
    } for v in visits]

@router.post("")
def schedule_site_visit(req: SiteVisitCreateRequest, db: Session = Depends(get_db)):
    customer = db.query(Customer).filter(Customer.id == req.customer_id).first()
    if not customer:
        raise HTTPException(status_code=404, detail="Customer not found")

    agent_id = req.assigned_agent_id or customer.assigned_agent_id
    if not agent_id:
        default_agent = db.query(User).filter(User.role == "SALES_AGENT").first()
        agent_id = default_agent.id if default_agent else "usr-agent-rahul"

    visit_num = f"SV-{random.randint(1000, 9999)}"

    visit = SiteVisit(
        tenant_id=customer.tenant_id,
        visit_number=visit_num,
        customer_id=customer.id,
        project_id=req.project_id,
        preferred_unit_id=req.preferred_unit_id,
        assigned_agent_id=agent_id,
        scheduled_date=req.scheduled_date,
        pickup_required=req.pickup_required,
        pickup_address=req.pickup_address,
        visitors_count=req.visitors_count,
        status="SCHEDULED",
        agent_notes=req.agent_notes
    )
    db.add(visit)

    # Log timeline
    proj = db.query(Project).filter(Project.id == req.project_id).first()
    proj_name = proj.name if proj else "Project"
    timeline = CustomerTimelineActivity(
        tenant_id=customer.tenant_id,
        customer_id=customer.id,
        event_type="SITE_VISIT_SCHEDULED",
        title=f"Site Visit Scheduled for {proj_name}",
        description=f"Visit scheduled on {req.scheduled_date.strftime('%b %d, %Y %I:%M %p')}. Visitors: {req.visitors_count}",
        actor_name="Agent / Customer"
    )
    db.add(timeline)
    db.commit()

    return {"message": "Site visit scheduled successfully", "visit_id": visit.id, "visit_number": visit.visit_number}

@router.post("/{visit_id}/feedback")
def submit_visit_feedback(visit_id: str, req: SiteVisitFeedbackRequest, db: Session = Depends(get_db)):
    visit = db.query(SiteVisit).filter(SiteVisit.id == visit_id).first()
    if not visit:
        raise HTTPException(status_code=404, detail="Site visit not found")

    visit.status = req.status
    visit.feedback_rating = req.feedback_rating
    visit.customer_interest_level = req.customer_interest_level
    visit.feedback_notes = req.feedback_notes
    visit.agent_notes = req.agent_notes
    visit.next_action = req.next_action

    # Log timeline
    timeline = CustomerTimelineActivity(
        tenant_id=visit.tenant_id,
        customer_id=visit.customer_id,
        event_type="SITE_VISIT_DONE",
        title=f"Site Visit Completed - Rating: {'★'* (req.feedback_rating or 5)}",
        description=f"Interest Level: {req.customer_interest_level}. Feedback: {req.feedback_notes}",
        actor_name="Sales Agent"
    )
    db.add(timeline)
    db.commit()

    # Trigger Workflows
    WorkflowExecutionService.evaluate_and_execute_workflows(
        db, visit.tenant_id, "ON_SITE_VISIT_COMPLETED", {
            "visit_id": visit.id,
            "id": visit.id,
            "title": f"Site Visit {visit.visit_number} Completed",
            "assigned_agent_id": visit.assigned_agent_id,
            "rating": visit.feedback_rating,
            "interest_level": visit.customer_interest_level
        }
    )

    return {"message": "Feedback recorded successfully", "status": visit.status}
