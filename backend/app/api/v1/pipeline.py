from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session
from pydantic import BaseModel
from typing import Optional, List, Dict, Any
from datetime import datetime, timezone
import random
from backend.app.core.database import get_db
from backend.app.models.pipeline import Opportunity, FollowUp, TaskItem
from backend.app.models.customer import Customer, CustomerTimelineActivity
from backend.app.models.property import Project, PropertyUnit
from backend.app.models.organization import User

router = APIRouter(prefix="/pipeline", tags=["Sales Pipeline & Opportunities Kanban"])

PIPELINE_STAGES = [
    {"id": "QUALIFIED", "label": "Qualified", "probability": 25},
    {"id": "REQUIREMENT_CAPTURED", "label": "Requirement Captured", "probability": 40},
    {"id": "PROPERTY_MATCHED", "label": "Property Matched", "probability": 50},
    {"id": "SITE_VISIT", "label": "Site Visit", "probability": 65},
    {"id": "NEGOTIATION", "label": "Negotiation", "probability": 85},
    {"id": "CLOSED_WON", "label": "Closed Won (Booked)", "probability": 100},
    {"id": "CLOSED_LOST", "label": "Closed Lost", "probability": 0}
]

class MoveOpportunityRequest(BaseModel):
    stage: str
    probability_percentage: Optional[int] = None
    lost_reason: Optional[str] = None
    lost_notes: Optional[str] = None

class CreateFollowUpRequest(BaseModel):
    customer_id: str
    opportunity_id: Optional[str] = None
    assigned_user_id: Optional[str] = None
    follow_up_type: str = "PHONE_CALL"
    due_date: datetime
    title: str
    notes: str = ""

class CreateTaskRequest(BaseModel):
    assigned_user_id: str
    related_entity_type: str = "LEAD"
    related_entity_id: Optional[str] = None
    title: str
    description: str = ""
    priority: str = "MEDIUM"
    due_date: Optional[datetime] = None

@router.get("/stages")
def get_pipeline_stages():
    return PIPELINE_STAGES

@router.get("/opportunities")
def list_opportunities(
    stage: Optional[str] = None,
    agent_id: Optional[str] = None,
    project_id: Optional[str] = None,
    db: Session = Depends(get_db)
):
    query = db.query(Opportunity)
    if stage:
        query = query.filter(Opportunity.stage == stage)
    if agent_id:
        query = query.filter(Opportunity.assigned_agent_id == agent_id)
    if project_id:
        query = query.filter(Opportunity.project_id == project_id)

    opps = query.order_by(Opportunity.created_at.desc()).all()
    customers_map = {c.id: f"{c.first_name} {c.last_name}".strip() for c in db.query(Customer).all()}
    projects_map = {p.id: p.name for p in db.query(Project).all()}
    units_map = {u.id: u.unit_number for u in db.query(PropertyUnit).all()}
    users_map = {u.id: u.full_name for u in db.query(User).all()}

    return [{
        "id": o.id,
        "opportunity_number": o.opportunity_number,
        "title": o.title,
        "customer_id": o.customer_id,
        "customer_name": customers_map.get(o.customer_id, "Customer"),
        "project_id": o.project_id,
        "project_name": projects_map.get(o.project_id, "Project"),
        "unit_id": o.unit_id,
        "unit_number": units_map.get(o.unit_id, "N/A"),
        "assigned_agent_id": o.assigned_agent_id,
        "assigned_agent_name": users_map.get(o.assigned_agent_id, "Unassigned"),
        "stage": o.stage,
        "probability_percentage": o.probability_percentage,
        "expected_deal_value": o.expected_deal_value,
        "expected_closing_date": o.expected_closing_date.isoformat() if o.expected_closing_date else None,
        "lost_reason": o.lost_reason,
        "notes": o.notes,
        "created_at": o.created_at.isoformat() if o.created_at else None
    } for o in opps]

@router.put("/opportunities/{opportunity_id}/stage")
def move_opportunity_stage(opportunity_id: str, req: MoveOpportunityRequest, db: Session = Depends(get_db)):
    opp = db.query(Opportunity).filter(Opportunity.id == opportunity_id).first()
    if not opp:
        raise HTTPException(status_code=404, detail="Opportunity not found")

    prev_stage = opp.stage
    opp.stage = req.stage
    
    # Auto-adjust probability if not provided
    if req.probability_percentage is not None:
        opp.probability_percentage = req.probability_percentage
    else:
        stage_cfg = next((s for s in PIPELINE_STAGES if s["id"] == req.stage), None)
        if stage_cfg:
            opp.probability_percentage = stage_cfg["probability"]

    if req.stage == "CLOSED_LOST":
        opp.lost_reason = req.lost_reason or "Unspecified"
        opp.lost_notes = req.lost_notes or ""

    # Log customer timeline
    timeline = CustomerTimelineActivity(
        tenant_id=opp.tenant_id,
        customer_id=opp.customer_id,
        event_type="PIPELINE_STAGE_CHANGED",
        title=f"Deal Progressed: {prev_stage} → {req.stage}",
        description=f"Opportunity {opp.opportunity_number} moved to {req.stage} (Probability: {opp.probability_percentage}%)",
        actor_name="Sales Team"
    )
    db.add(timeline)
    db.commit()

    return {"message": "Opportunity stage updated", "stage": opp.stage, "probability": opp.probability_percentage}

@router.get("/follow-ups")
def list_follow_ups(assigned_user_id: Optional[str] = None, status: Optional[str] = None, db: Session = Depends(get_db)):
    query = db.query(FollowUp)
    if assigned_user_id:
        query = query.filter(FollowUp.assigned_user_id == assigned_user_id)
    if status:
        query = query.filter(FollowUp.status == status)

    follow_ups = query.order_by(FollowUp.due_date.asc()).all()
    customers_map = {c.id: f"{c.first_name} {c.last_name}".strip() for c in db.query(Customer).all()}
    users_map = {u.id: u.full_name for u in db.query(User).all()}

    return [{
        "id": f.id,
        "title": f.title,
        "customer_id": f.customer_id,
        "customer_name": customers_map.get(f.customer_id, "Customer"),
        "opportunity_id": f.opportunity_id,
        "assigned_user_id": f.assigned_user_id,
        "assigned_user_name": users_map.get(f.assigned_user_id, "Agent"),
        "follow_up_type": f.follow_up_type,
        "due_date": f.due_date.isoformat() if f.due_date else None,
        "status": f.status,
        "notes": f.notes
    } for f in follow_ups]

@router.post("/follow-ups")
def create_follow_up(req: CreateFollowUpRequest, db: Session = Depends(get_db)):
    customer = db.query(Customer).filter(Customer.id == req.customer_id).first()
    if not customer:
        raise HTTPException(status_code=404, detail="Customer not found")

    fu = FollowUp(
        tenant_id=customer.tenant_id,
        customer_id=customer.id,
        opportunity_id=req.opportunity_id,
        assigned_user_id=req.assigned_user_id or customer.assigned_agent_id or "usr-agent-rahul",
        follow_up_type=req.follow_up_type,
        due_date=req.due_date,
        status="PENDING",
        title=req.title,
        notes=req.notes
    )
    db.add(fu)
    db.commit()
    return {"message": "Follow-up created successfully", "follow_up_id": fu.id}

@router.get("/tasks")
def list_tasks(assigned_user_id: Optional[str] = None, status: Optional[str] = None, db: Session = Depends(get_db)):
    query = db.query(TaskItem)
    if assigned_user_id:
        query = query.filter(TaskItem.assigned_user_id == assigned_user_id)
    if status:
        query = query.filter(TaskItem.status == status)

    tasks = query.order_by(TaskItem.created_at.desc()).all()
    users_map = {u.id: u.full_name for u in db.query(User).all()}

    return [{
        "id": t.id,
        "title": t.title,
        "description": t.description,
        "priority": t.priority,
        "status": t.status,
        "related_entity_type": t.related_entity_type,
        "related_entity_id": t.related_entity_id,
        "assigned_user_id": t.assigned_user_id,
        "assigned_user_name": users_map.get(t.assigned_user_id, "User"),
        "due_date": t.due_date.isoformat() if t.due_date else None,
        "created_at": t.created_at.isoformat() if t.created_at else None
    } for t in tasks]
