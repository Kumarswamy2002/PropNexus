import logging
from typing import Dict, Any, List, Optional
from datetime import datetime, timezone, timedelta
from sqlalchemy.orm import Session
from backend.app.models.audit import WorkflowRule, NotificationRecord, ImmutableAuditLog
from backend.app.models.pipeline import TaskItem
from backend.app.models.lead import Lead
from backend.app.models.organization import User

logger = logging.getLogger("PropNexusWorkflow")

class WorkflowExecutionService:
    """
    Event-driven Workflow Automation Engine (IF-THIS-THEN-THAT)
    Triggers:
      - ON_LEAD_CREATED
      - ON_LEAD_SCORE_HOT
      - ON_SITE_VISIT_COMPLETED
      - ON_BOOKING_HELD
      - ON_PAYMENT_OVERDUE
    """
    @staticmethod
    def evaluate_and_execute_workflows(db: Session, tenant_id: str, trigger_event: str, context_payload: Dict[str, Any]):
        rules = db.query(WorkflowRule).filter(
            WorkflowRule.tenant_id == tenant_id,
            WorkflowRule.trigger_event == trigger_event,
            WorkflowRule.is_active == True
        ).all()

        for rule in rules:
            try:
                # Check conditions
                conditions_met = WorkflowExecutionService._evaluate_conditions(rule.conditions_json or [], context_payload)
                if conditions_met:
                    logger.info(f"Executing workflow rule: {rule.name} (Trigger: {trigger_event})")
                    WorkflowExecutionService._execute_actions(db, tenant_id, rule.actions_json or [], context_payload)
                    rule.execution_count = (rule.execution_count or 0) + 1
                    db.commit()
            except Exception as e:
                logger.error(f"Error executing workflow rule {rule.id}: {e}", exc_info=True)

    @staticmethod
    def _evaluate_conditions(conditions: List[Dict[str, Any]], payload: Dict[str, Any]) -> bool:
        if not conditions:
            return True
        for cond in conditions:
            field = cond.get("field")
            op = cond.get("operator", "==")
            expected = cond.get("value")
            actual = payload.get(field)

            if op == "==" and actual != expected:
                return False
            elif op == "!=" and actual == expected:
                return False
            elif op == ">=" and (actual is None or actual < expected):
                return False
            elif op == "<=" and (actual is None or actual > expected):
                return False
            elif op == ">" and (actual is None or actual <= expected):
                return False
            elif op == "<" and (actual is None or actual >= expected):
                return False
            elif op == "in" and actual not in (expected if isinstance(expected, list) else [expected]):
                return False
        return True

    @staticmethod
    def _execute_actions(db: Session, tenant_id: str, actions: List[Dict[str, Any]], payload: Dict[str, Any]):
        now = datetime.now(timezone.utc)
        for act in actions:
            action_type = act.get("action")
            
            if action_type == "CREATE_TASK":
                task = TaskItem(
                    tenant_id=tenant_id,
                    assigned_user_id=payload.get("assigned_agent_id") or payload.get("user_id") or "system",
                    related_entity_type=payload.get("entity_type", "LEAD"),
                    related_entity_id=payload.get("id"),
                    title=act.get("title", f"Automated Task: {payload.get('title', 'Follow-up')}"),
                    description=act.get("description", "System generated task based on workflow rule."),
                    priority=act.get("priority", "HIGH"),
                    status="TODO",
                    due_date=now + timedelta(days=act.get("due_days", 1))
                )
                db.add(task)

            elif action_type == "SEND_NOTIFICATION":
                target_user_id = payload.get("assigned_agent_id") or payload.get("user_id")
                if target_user_id:
                    notif = NotificationRecord(
                        tenant_id=tenant_id,
                        user_id=target_user_id,
                        title=act.get("title", "Workflow Alert"),
                        message=act.get("message", "A workflow rule was triggered for your assigned record."),
                        notification_type=act.get("type", "INFO"),
                        category="WORKFLOW"
                    )
                    db.add(notif)

            elif action_type == "REASSIGN_SENIOR_SPECIALIST":
                # Find available senior manager or agent
                senior_user = db.query(User).filter(
                    User.tenant_id == tenant_id,
                    User.role.in_(["SALES_MANAGER", "ORG_ADMIN"])
                ).first()
                if senior_user and payload.get("lead_id"):
                    lead = db.query(Lead).filter(Lead.id == payload["lead_id"]).first()
                    if lead:
                        lead.assigned_agent_id = senior_user.id

        db.commit()

class AuditLoggingService:
    """Immutable Audit Trail Logger with before/after state diffing."""
    @staticmethod
    def log(
        db: Session,
        tenant_id: str,
        action: str,
        entity_type: str,
        entity_id: str,
        user_id: Optional[str] = None,
        user_name: str = "System",
        previous_value: Optional[Dict[str, Any]] = None,
        new_value: Optional[Dict[str, Any]] = None,
        ip_address: str = "127.0.0.1"
    ) -> ImmutableAuditLog:
        audit = ImmutableAuditLog(
            tenant_id=tenant_id,
            user_id=user_id,
            user_name=user_name,
            action=action,
            entity_type=entity_type,
            entity_id=entity_id,
            previous_value=previous_value,
            new_value=new_value,
            ip_address=ip_address
        )
        db.add(audit)
        db.commit()
        return audit
