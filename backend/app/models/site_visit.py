from datetime import datetime, timezone
import uuid
from sqlalchemy import Column, String, Integer, Float, Boolean, DateTime, Text, ForeignKey, JSON
from sqlalchemy.orm import relationship
from backend.app.core.database import Base

def generate_uuid() -> str:
    return str(uuid.uuid4())

def utc_now() -> datetime:
    return datetime.now(timezone.utc)

class SiteVisit(Base):
    __tablename__ = "site_visits"

    id = Column(String(64), primary_key=True, default=generate_uuid)
    tenant_id = Column(String(64), ForeignKey("organizations.id"), nullable=False, index=True)
    visit_number = Column(String(32), unique=True, index=True, nullable=False) # e.g. SV-2041
    customer_id = Column(String(64), ForeignKey("customers.id"), nullable=False, index=True)
    project_id = Column(String(64), ForeignKey("projects.id"), nullable=False, index=True)
    preferred_unit_id = Column(String(64), nullable=True)
    assigned_agent_id = Column(String(64), ForeignKey("users.id"), nullable=False, index=True)
    
    scheduled_date = Column(DateTime, nullable=False)
    pickup_required = Column(Boolean, default=False)
    pickup_address = Column(String(255), default="")
    visitors_count = Column(Integer, default=2)
    
    status = Column(String(32), default="SCHEDULED", index=True) # REQUESTED, SCHEDULED, CONFIRMED, COMPLETED, CANCELLED, NO_SHOW
    feedback_rating = Column(Integer, nullable=True) # 1 to 5 stars
    customer_interest_level = Column(String(32), nullable=True) # VERY_HIGH, HIGH, MODERATE, LOW, NOT_INTERESTED
    feedback_notes = Column(Text, default="")
    agent_notes = Column(Text, default="")
    next_action = Column(String(128), default="FOLLOW_UP_CALL")
    created_at = Column(DateTime, default=utc_now)
    updated_at = Column(DateTime, default=utc_now, onupdate=utc_now)
