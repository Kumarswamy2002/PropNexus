from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session
from pydantic import BaseModel
from typing import Optional, List, Dict, Any
from backend.app.core.database import get_db
from backend.app.models.audit import WorkflowRule
from backend.app.services.workflow_service import WorkflowExecutionService

router = APIRouter(prefix="/workflows", tags=["Workflow Automation Engine"])

class CreateWorkflowRuleRequest(BaseModel):
    name: str
    trigger_event: str # ON_LEAD_CREATED, ON_LEAD_SCORE_HOT, ON_SITE_VISIT_COMPLETED, ON_BOOKING_HELD, ON_PAYMENT_OVERDUE
    conditions_json: List[Dict[str, Any]] = []
    actions_json: List[Dict[str, Any]] = []
    is_active: bool = True

class ToggleWorkflowRequest(BaseModel):
    is_active: bool

@router.get("/rules")
def list_workflow_rules(db: Session = Depends(get_db)):
    rules = db.query(WorkflowRule).all()
    return [{
        "id": r.id,
        "name": r.name,
        "trigger_event": r.trigger_event,
        "conditions": r.conditions_json,
        "actions": r.actions_json,
        "is_active": r.is_active,
        "execution_count": r.execution_count,
        "created_at": r.created_at.isoformat() if r.created_at else None
    } for r in rules]

@router.post("/rules")
def create_workflow_rule(req: CreateWorkflowRuleRequest, db: Session = Depends(get_db)):
    rule = WorkflowRule(
        tenant_id="org-apex-realty",
        name=req.name,
        trigger_event=req.trigger_event,
        conditions_json=req.conditions_json,
        actions_json=req.actions_json,
        is_active=req.is_active
    )
    db.add(rule)
    db.commit()
    db.refresh(rule)
    return {"message": "Workflow rule created successfully", "rule_id": rule.id}

@router.put("/rules/{rule_id}/toggle")
def toggle_workflow_rule(rule_id: str, req: ToggleWorkflowRequest, db: Session = Depends(get_db)):
    rule = db.query(WorkflowRule).filter(WorkflowRule.id == rule_id).first()
    if not rule:
        raise HTTPException(status_code=404, detail="Workflow rule not found")
    
    rule.is_active = req.is_active
    db.commit()
    return {"message": f"Workflow rule {'activated' if req.is_active else 'paused'}", "is_active": rule.is_active}
