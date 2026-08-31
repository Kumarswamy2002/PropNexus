from datetime import datetime, timezone
import uuid
from sqlalchemy import Column, String, Integer, Float, Boolean, DateTime, Text, ForeignKey, JSON
from sqlalchemy.orm import relationship
from backend.app.core.database import Base

def generate_uuid() -> str:
    return str(uuid.uuid4())

def utc_now() -> datetime:
    return datetime.now(timezone.utc)

class Lead(Base):
    __tablename__ = "leads"

    id = Column(String(64), primary_key=True, default=generate_uuid)
    tenant_id = Column(String(64), ForeignKey("organizations.id"), nullable=False, index=True)
    lead_number = Column(String(32), unique=True, index=True, nullable=False) # e.g. PN-10234
    first_name = Column(String(128), nullable=False)
    last_name = Column(String(128), default="")
    email = Column(String(255), index=True, nullable=True)
    phone = Column(String(32), index=True, nullable=False)
    city = Column(String(128), default="")
    source = Column(String(64), default="WEBSITE") # WEBSITE, MAGICBRICKS, 99ACRES, META_ADS, BROKER, WALK_IN, REFERRAL
    campaign = Column(String(128), nullable=True)
    property_interest = Column(String(255), nullable=True) # e.g. "Apex Skyview - 3 BHK"
    property_type = Column(String(64), default="APARTMENT") # APARTMENT, VILLA, PENTHOUSE, PLOT, COMMERCIAL
    budget_min = Column(Float, default=0.0)
    budget_max = Column(Float, default=0.0)
    preferred_location = Column(String(255), default="")
    
    # Lead Status & Scoring
    status = Column(String(32), default="NEW", index=True) # NEW, CONTACTED, QUALIFIED, PROPERTY_MATCHED, SITE_VISIT, NEGOTIATION, BOOKING, CONVERTED, UNQUALIFIED, LOST
    stage = Column(String(32), default="NEW")
    score = Column(Integer, default=20) # 0 to 100
    category = Column(String(16), default="WARM") # COLD, WARM, HOT, VERY_HOT
    score_breakdown_json = Column(JSON, default=dict)
    lost_reason = Column(String(255), nullable=True)
    
    # Assignment
    assigned_agent_id = Column(String(64), ForeignKey("users.id"), nullable=True, index=True)
    assigned_team_id = Column(String(64), ForeignKey("teams.id"), nullable=True)
    referred_broker_id = Column(String(64), nullable=True)
    
    # Engagement Timestamps
    last_contacted_at = Column(DateTime, nullable=True)
    next_follow_up_at = Column(DateTime, nullable=True)
    is_duplicate = Column(Boolean, default=False)
    duplicate_of_id = Column(String(64), nullable=True)
    notes = Column(Text, default="")
    custom_fields = Column(JSON, default=dict)
    created_at = Column(DateTime, default=utc_now)
    updated_at = Column(DateTime, default=utc_now, onupdate=utc_now)

    activities = relationship("LeadActivity", back_populates="lead", cascade="all, delete-orphan")

class LeadActivity(Base):
    __tablename__ = "lead_activities"

    id = Column(String(64), primary_key=True, default=generate_uuid)
    tenant_id = Column(String(64), ForeignKey("organizations.id"), nullable=False, index=True)
    lead_id = Column(String(64), ForeignKey("leads.id"), nullable=False, index=True)
    user_id = Column(String(64), nullable=True)
    activity_type = Column(String(32), nullable=False) # CALL, EMAIL, WHATSAPP, NOTE, STATUS_CHANGE, SITE_VISIT_SCHEDULED, SCORE_UPDATE
    title = Column(String(255), nullable=False)
    description = Column(Text, default="")
    metadata_json = Column(JSON, default=dict)
    created_at = Column(DateTime, default=utc_now)

    lead = relationship("Lead", back_populates="activities")
