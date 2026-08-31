from datetime import datetime, timezone
import uuid
from sqlalchemy import Column, String, Integer, Float, Boolean, DateTime, Text, ForeignKey, JSON
from sqlalchemy.orm import relationship
from backend.app.core.database import Base

def generate_uuid() -> str:
    return str(uuid.uuid4())

def utc_now() -> datetime:
    return datetime.now(timezone.utc)

class DocumentVault(Base):
    __tablename__ = "document_vault"

    id = Column(String(64), primary_key=True, default=generate_uuid)
    tenant_id = Column(String(64), ForeignKey("organizations.id"), nullable=False, index=True)
    entity_type = Column(String(32), nullable=False) # CUSTOMER, PROPERTY, BOOKING, BROKER, PROJECT
    entity_id = Column(String(64), nullable=False, index=True)
    title = Column(String(255), nullable=False)
    doc_type = Column(String(64), nullable=False) # KYC_PAN, KYC_AADHAAR, ALLOTMENT_LETTER, SALE_AGREEMENT, PAYMENT_RECEIPT, FLOOR_PLAN, BROCHURE
    file_path = Column(String(512), nullable=False)
    file_size_bytes = Column(Integer, default=102400)
    mime_type = Column(String(64), default="application/pdf")
    version = Column(Integer, default=1)
    status = Column(String(32), default="VERIFIED") # PENDING_REVIEW, VERIFIED, REJECTED, EXPIRED
    uploaded_by_user_id = Column(String(64), nullable=True)
    is_customer_visible = Column(Boolean, default=True)
    created_at = Column(DateTime, default=utc_now)

class WorkflowRule(Base):
    __tablename__ = "workflow_rules"

    id = Column(String(64), primary_key=True, default=generate_uuid)
    tenant_id = Column(String(64), ForeignKey("organizations.id"), nullable=False, index=True)
    name = Column(String(255), nullable=False)
    trigger_event = Column(String(64), nullable=False) # ON_LEAD_CREATED, ON_LEAD_SCORE_HOT, ON_SITE_VISIT_COMPLETED, ON_BOOKING_HELD, ON_PAYMENT_OVERDUE
    conditions_json = Column(JSON, default=list) # [{"field": "budget_max", "operator": ">=", "value": 10000000}]
    actions_json = Column(JSON, default=list) # [{"action": "ASSIGN_SENIOR_AGENT"}, {"action": "SEND_WHATSAPP_BROCHURE"}, {"action": "CREATE_TASK"}]
    is_active = Column(Boolean, default=True)
    execution_count = Column(Integer, default=0)
    created_at = Column(DateTime, default=utc_now)

class NotificationRecord(Base):
    __tablename__ = "notifications"

    id = Column(String(64), primary_key=True, default=generate_uuid)
    tenant_id = Column(String(64), ForeignKey("organizations.id"), nullable=False, index=True)
    user_id = Column(String(64), ForeignKey("users.id"), nullable=False, index=True)
    title = Column(String(255), nullable=False)
    message = Column(Text, nullable=False)
    notification_type = Column(String(32), default="INFO") # INFO, SUCCESS, WARNING, URGENT
    category = Column(String(32), default="LEAD") # LEAD, VISIT, BOOKING, PAYMENT, WORKFLOW
    is_read = Column(Boolean, default=False)
    link_url = Column(String(255), nullable=True)
    created_at = Column(DateTime, default=utc_now)

class ImmutableAuditLog(Base):
    __tablename__ = "audit_logs"

    id = Column(String(64), primary_key=True, default=generate_uuid)
    tenant_id = Column(String(64), ForeignKey("organizations.id"), nullable=False, index=True)
    user_id = Column(String(64), nullable=True, index=True)
    user_name = Column(String(128), default="System")
    action = Column(String(64), nullable=False, index=True) # LEAD_ASSIGNED, PROPERTY_STATUS_CHANGED, INVENTORY_HELD, BOOKING_CREATED, PAYMENT_RECORDED, COMMISSION_APPROVED, ROLE_CHANGED
    entity_type = Column(String(64), nullable=False) # Lead, PropertyUnit, Booking, Payment, User
    entity_id = Column(String(64), nullable=False, index=True)
    previous_value = Column(JSON, nullable=True)
    new_value = Column(JSON, nullable=True)
    ip_address = Column(String(64), default="127.0.0.1")
    created_at = Column(DateTime, default=utc_now, index=True)
