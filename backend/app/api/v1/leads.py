from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy.orm import Session
from pydantic import BaseModel, EmailStr
from typing import Optional, List, Dict, Any
from datetime import datetime, timezone
import random
from backend.app.core.database import get_db
from backend.app.models.lead import Lead, LeadActivity
from backend.app.models.organization import User
from backend.app.services.lead_service import LeadScoringService, LeadDeduplicationService
from backend.app.services.workflow_service import WorkflowExecutionService, AuditLoggingService

router = APIRouter(prefix="/leads", tags=["Lead Management & Scoring"])

class LeadCreateRequest(BaseModel):
    first_name: str
    last_name: str = ""
    email: Optional[str] = None
    phone: str
    city: str = "Bangalore"
    source: str = "WEBSITE"
    campaign: Optional[str] = None
    property_interest: Optional[str] = None
    property_type: str = "APARTMENT"
    budget_min: float = 0.0
    budget_max: float = 0.0
    preferred_location: str = ""
    assigned_agent_id: Optional[str] = None
    notes: str = ""

class LeadUpdateRequest(BaseModel):
    status: Optional[str] = None
    assigned_agent_id: Optional[str] = None
    budget_min: Optional[float] = None
    budget_max: Optional[float] = None
    preferred_location: Optional[str] = None
    property_type: Optional[str] = None
    lost_reason: Optional[str] = None
    notes: Optional[str] = None

class MergeLeadsRequest(BaseModel):
    primary_lead_id: str
    secondary_lead_id: str

class LeadActivityCreateRequest(BaseModel):
    activity_type: str # CALL, EMAIL, WHATSAPP, NOTE
    title: str
    description: str = ""
    metadata_json: Optional[Dict[str, Any]] = None

@router.get("")
@router.get("/")
def list_leads(
    status: Optional[str] = None,
    category: Optional[str] = None,
    assigned_agent_id: Optional[str] = None,
    search: Optional[str] = None,
    db: Session = Depends(get_db)
):
    query = db.query(Lead).filter(Lead.is_duplicate == False)
    
    if status:
        query = query.filter(Lead.status == status)
    if category:
        query = query.filter(Lead.category == category)
    if assigned_agent_id:
        query = query.filter(Lead.assigned_agent_id == assigned_agent_id)
    if search:
        search_fmt = f"%{search}%"
        query = query.filter(
            (Lead.first_name.ilike(search_fmt)) |
            (Lead.last_name.ilike(search_fmt)) |
            (Lead.phone.ilike(search_fmt)) |
            (Lead.email.ilike(search_fmt)) |
            (Lead.lead_number.ilike(search_fmt))
        )
    
    leads = query.order_by(Lead.created_at.desc()).all()
    users_map = {u.id: u.full_name for u in db.query(User).all()}
    
    return [{
        "id": l.id,
        "lead_number": l.lead_number,
        "first_name": l.first_name,
        "last_name": l.last_name,
        "full_name": f"{l.first_name} {l.last_name}".strip(),
        "email": l.email,
        "phone": l.phone,
        "city": l.city,
        "source": l.source,
        "campaign": l.campaign,
        "property_interest": l.property_interest,
        "property_type": l.property_type,
        "budget_min": l.budget_min,
        "budget_max": l.budget_max,
        "preferred_location": l.preferred_location,
        "status": l.status,
        "score": l.score,
        "category": l.category,
        "score_breakdown": l.score_breakdown_json,
        "assigned_agent_id": l.assigned_agent_id,
        "assigned_agent_name": users_map.get(l.assigned_agent_id, "Unassigned"),
        "notes": l.notes,
        "created_at": l.created_at.isoformat() if l.created_at else None
    } for l in leads]

@router.get("/duplicates/scan")
def scan_all_duplicates(db: Session = Depends(get_db)):
    """Scans and groups leads that share matching phone numbers or emails for 1-click merge."""
    leads = db.query(Lead).filter(Lead.is_duplicate == False).all()
    duplicate_groups = []
    seen_ids = set()

    for lead in leads:
        if lead.id in seen_ids:
            continue
        matches = LeadDeduplicationService.find_potential_duplicates(
            db, lead.tenant_id, lead.phone, lead.email, exclude_lead_id=lead.id
        )
        if matches:
            group = [lead] + matches
            for m in group:
                seen_ids.add(m.id)
            duplicate_groups.append({
                "match_reason": f"Shared Contact: {lead.phone} / {lead.email or 'N/A'}",
                "leads": [{
                    "id": l.id,
                    "lead_number": l.lead_number,
                    "name": f"{l.first_name} {l.last_name}".strip(),
                    "phone": l.phone,
                    "email": l.email,
                    "source": l.source,
                    "score": l.score,
                    "category": l.category,
                    "status": l.status,
                    "created_at": l.created_at.isoformat() if l.created_at else None
                } for l in group]
            })
    return duplicate_groups

@router.get("/{lead_id}")
def get_lead_details(lead_id: str, db: Session = Depends(get_db)):
    lead = db.query(Lead).filter(Lead.id == lead_id).first()
    if not lead:
        raise HTTPException(status_code=404, detail="Lead not found")
    
    activities = db.query(LeadActivity).filter(LeadActivity.lead_id == lead.id).order_by(LeadActivity.created_at.desc()).all()
    users_map = {u.id: u.full_name for u in db.query(User).all()}

    # Check for potential duplicates
    potential_duplicates = LeadDeduplicationService.find_potential_duplicates(
        db, lead.tenant_id, lead.phone, lead.email, exclude_lead_id=lead.id
    )

    return {
        "lead": {
            "id": lead.id,
            "lead_number": lead.lead_number,
            "first_name": lead.first_name,
            "last_name": lead.last_name,
            "full_name": f"{lead.first_name} {lead.last_name}".strip(),
            "email": lead.email,
            "phone": lead.phone,
            "city": lead.city,
            "source": lead.source,
            "campaign": lead.campaign,
            "property_interest": lead.property_interest,
            "property_type": lead.property_type,
            "budget_min": lead.budget_min,
            "budget_max": lead.budget_max,
            "preferred_location": lead.preferred_location,
            "status": lead.status,
            "score": lead.score,
            "category": lead.category,
            "score_breakdown": lead.score_breakdown_json,
            "assigned_agent_id": lead.assigned_agent_id,
            "assigned_agent_name": users_map.get(lead.assigned_agent_id, "Unassigned"),
            "notes": lead.notes,
            "created_at": lead.created_at.isoformat() if lead.created_at else None
        },
        "activities": [{
            "id": a.id,
            "activity_type": a.activity_type,
            "title": a.title,
            "description": a.description,
            "created_at": a.created_at.isoformat() if a.created_at else None
        } for a in activities],
        "potential_duplicates": [{
            "id": d.id,
            "lead_number": d.lead_number,
            "name": f"{d.first_name} {d.last_name}".strip(),
            "phone": d.phone,
            "email": d.email,
            "score": d.score,
            "source": d.source
        } for d in potential_duplicates]
    }

@router.post("")
def create_lead(req: LeadCreateRequest, db: Session = Depends(get_db)):
    # Auto-generate lead number
    lead_num = f"PN-{random.randint(10000, 99999)}"
    
    # Assign default agent if not provided
    agent_id = req.assigned_agent_id
    if not agent_id:
        default_agent = db.query(User).filter(User.role == "SALES_AGENT").first()
        if default_agent:
            agent_id = default_agent.id

    lead = Lead(
        tenant_id="org-apex-realty",
        lead_number=lead_num,
        first_name=req.first_name,
        last_name=req.last_name,
        email=req.email,
        phone=req.phone,
        city=req.city,
        source=req.source,
        campaign=req.campaign,
        property_interest=req.property_interest,
        property_type=req.property_type,
        budget_min=req.budget_min,
        budget_max=req.budget_max,
        preferred_location=req.preferred_location,
        assigned_agent_id=agent_id,
        notes=req.notes
    )

    # Dynamic Scoring
    score, category, breakdown = LeadScoringService.calculate_score(lead)
    lead.score = score
    lead.category = category
    lead.score_breakdown_json = breakdown

    db.add(lead)
    db.commit()
    db.refresh(lead)

    # Initial Ingestion Activity
    act = LeadActivity(
        tenant_id=lead.tenant_id,
        lead_id=lead.id,
        activity_type="SYSTEM",
        title=f"Lead Ingested via {req.source}",
        description=f"Calculated initial lead score: {score}/100 ({category}).",
        metadata_json={"score": score, "category": category}
    )
    db.add(act)
    db.commit()

    # Trigger Workflows
    trigger = "ON_LEAD_SCORE_HOT" if category in ["HOT", "VERY_HOT"] else "ON_LEAD_CREATED"
    WorkflowExecutionService.evaluate_and_execute_workflows(
        db, lead.tenant_id, trigger, {
            "lead_id": lead.id,
            "id": lead.id,
            "title": f"Lead {lead.lead_number} ({lead.first_name})",
            "budget_max": lead.budget_max,
            "assigned_agent_id": lead.assigned_agent_id,
            "score": lead.score,
            "category": lead.category
        }
    )

    return {"message": "Lead created successfully", "lead_id": lead.id, "lead_number": lead.lead_number, "score": score, "category": category}

@router.put("/{lead_id}")
def update_lead(lead_id: str, req: LeadUpdateRequest, db: Session = Depends(get_db)):
    lead = db.query(Lead).filter(Lead.id == lead_id).first()
    if not lead:
        raise HTTPException(status_code=404, detail="Lead not found")
    
    prev_status = lead.status
    if req.status:
        lead.status = req.status
    if req.assigned_agent_id:
        lead.assigned_agent_id = req.assigned_agent_id
    if req.budget_min is not None:
        lead.budget_min = req.budget_min
    if req.budget_max is not None:
        lead.budget_max = req.budget_max
    if req.preferred_location is not None:
        lead.preferred_location = req.preferred_location
    if req.property_type is not None:
        lead.property_type = req.property_type
    if req.lost_reason:
        lead.lost_reason = req.lost_reason
    if req.notes is not None:
        lead.notes = req.notes

    # Re-calculate score
    score, category, breakdown = LeadScoringService.calculate_score(lead)
    lead.score = score
    lead.category = category
    lead.score_breakdown_json = breakdown

    # Log status change if modified
    if req.status and req.status != prev_status:
        act = LeadActivity(
            tenant_id=lead.tenant_id,
            lead_id=lead.id,
            activity_type="STATUS_CHANGE",
            title=f"Status changed from {prev_status} to {req.status}",
            description=f"Updated lead state. New score: {score}/100 ({category})."
        )
        db.add(act)

    db.commit()
    db.refresh(lead)
    return {"message": "Lead updated successfully", "lead": lead}

@router.post("/merge")
def merge_duplicate_leads(req: MergeLeadsRequest, db: Session = Depends(get_db)):
    primary = db.query(Lead).filter(Lead.id == req.primary_lead_id).first()
    secondary = db.query(Lead).filter(Lead.id == req.secondary_lead_id).first()
    if not primary or not secondary:
        raise HTTPException(status_code=404, detail="One or both leads not found")

    merged = LeadDeduplicationService.merge_leads(db, primary, secondary)
    return {"message": f"Successfully merged {secondary.lead_number} into {primary.lead_number}", "lead_id": merged.id}

@router.post("/{lead_id}/activities")
def add_lead_activity(lead_id: str, req: LeadActivityCreateRequest, db: Session = Depends(get_db)):
    lead = db.query(Lead).filter(Lead.id == lead_id).first()
    if not lead:
        raise HTTPException(status_code=404, detail="Lead not found")
    
    act = LeadActivity(
        tenant_id=lead.tenant_id,
        lead_id=lead.id,
        activity_type=req.activity_type,
        title=req.title,
        description=req.description,
        metadata_json=req.metadata_json or {}
    )
    db.add(act)
    lead.last_contacted_at = datetime.now(timezone.utc)
    db.commit()
    return {"message": "Activity recorded successfully", "activity_id": act.id}
