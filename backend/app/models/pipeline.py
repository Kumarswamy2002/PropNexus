from datetime import datetime, timezone
import uuid
from sqlalchemy import Column, String, Integer, Float, Boolean, DateTime, Text, ForeignKey, JSON
from sqlalchemy.orm import relationship
from backend.app.core.database import Base

def generate_uuid() -> str:
    return str(uuid.uuid4())

def utc_now() -> datetime:
    return datetime.now(timezone.utc)

class Opportunity(Base):
    __tablename__ = "opportunities"

    id = Column(String(64), primary_key=True, default=generate_uuid)
    tenant_id = Column(String(64), ForeignKey("organizations.id"), nullable=False, index=True)
    opportunity_number = Column(String(32), unique=True, index=True, nullable=False) # OPP-9011
    title = Column(String(255), nullable=False) # e.g. "Rahul Verma - Apex Skyview 3BHK"
    customer_id = Column(String(64), ForeignKey("customers.id"), nullable=False, index=True)
    project_id = Column(String(64), ForeignKey("projects.id"), nullable=False, index=True)
    unit_id = Column(String(64), ForeignKey("property_units.id"), nullable=True)
    assigned_agent_id = Column(String(64), ForeignKey("users.id"), nullable=False, index=True)
    referred_broker_id = Column(String(64), nullable=True)
    
    # Pipeline Stage
    stage = Column(String(64), default="QUALIFIED", index=True) # QUALIFIED, REQUIREMENT_CAPTURED, PROPERTY_MATCHED, SITE_VISIT, NEGOTIATION, BOOKING_INITIATED, CLOSED_WON, CLOSED_LOST
    probability_percentage = Column(Integer, default=50) # 10% to 100%
    expected_deal_value = Column(Float, default=0.0) # In Currency
    expected_closing_date = Column(DateTime, nullable=True)
    
    lost_reason = Column(String(255), nullable=True) # BUDGET_MISMATCH, LOCATION_ISSUE, COMPETITOR_PROPERTY, CUSTOMER_POSTPONED, FINANCING_REJECTED
    lost_notes = Column(Text, default="")
    notes = Column(Text, default="")
    created_at = Column(DateTime, default=utc_now)
    updated_at = Column(DateTime, default=utc_now, onupdate=utc_now)

class FollowUp(Base):
    __tablename__ = "follow_ups"

    id = Column(String(64), primary_key=True, default=generate_uuid)
    tenant_id = Column(String(64), ForeignKey("organizations.id"), nullable=False, index=True)
    customer_id = Column(String(64), ForeignKey("customers.id"), nullable=False, index=True)
    opportunity_id = Column(String(64), ForeignKey("opportunities.id"), nullable=True)
    assigned_user_id = Column(String(64), ForeignKey("users.id"), nullable=False, index=True)
    
    follow_up_type = Column(String(32), default="PHONE_CALL") # PHONE_CALL, WHATSAPP, EMAIL, IN_PERSON_MEETING, VIRTUAL_TOUR
    due_date = Column(DateTime, nullable=False, index=True)
    status = Column(String(32), default="PENDING", index=True) # PENDING, COMPLETED, RESCHEDULED, MISSED
    title = Column(String(255), nullable=False)
    notes = Column(Text, default="")
    outcome_summary = Column(Text, default="")
    completed_at = Column(DateTime, nullable=True)
    created_at = Column(DateTime, default=utc_now)

class TaskItem(Base):
    __tablename__ = "task_items"

    id = Column(String(64), primary_key=True, default=generate_uuid)
    tenant_id = Column(String(64), ForeignKey("organizations.id"), nullable=False, index=True)
    assigned_user_id = Column(String(64), ForeignKey("users.id"), nullable=False, index=True)
    related_entity_type = Column(String(32), default="LEAD") # LEAD, CUSTOMER, OPPORTUNITY, BOOKING, PROPERTY
    related_entity_id = Column(String(64), nullable=True)
    title = Column(String(255), nullable=False)
    description = Column(Text, default="")
    priority = Column(String(16), default="MEDIUM") # LOW, MEDIUM, HIGH, URGENT
    status = Column(String(32), default="TODO") # TODO, IN_PROGRESS, COMPLETED, CANCELLED
    due_date = Column(DateTime, nullable=True)
    completed_at = Column(DateTime, nullable=True)
    created_at = Column(DateTime, default=utc_now)
