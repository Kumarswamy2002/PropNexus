from datetime import datetime, timezone
import uuid
from sqlalchemy import Column, String, Integer, Float, Boolean, DateTime, Text, ForeignKey, JSON
from sqlalchemy.orm import relationship
from backend.app.core.database import Base

def generate_uuid() -> str:
    return str(uuid.uuid4())

def utc_now() -> datetime:
    return datetime.now(timezone.utc)

class Customer(Base):
    __tablename__ = "customers"

    id = Column(String(64), primary_key=True, default=generate_uuid)
    tenant_id = Column(String(64), ForeignKey("organizations.id"), nullable=False, index=True)
    customer_number = Column(String(32), unique=True, index=True, nullable=False) # e.g. CUST-5011
    user_id = Column(String(64), ForeignKey("users.id"), nullable=True) # Linked login user if registered on customer portal
    first_name = Column(String(128), nullable=False)
    last_name = Column(String(128), default="")
    email = Column(String(255), index=True, nullable=True)
    phone = Column(String(32), index=True, nullable=False)
    alternate_phone = Column(String(32), nullable=True)
    current_address = Column(Text, default="")
    city = Column(String(128), default="")
    occupation = Column(String(128), default="")
    company_name = Column(String(128), default="")
    pan_number = Column(String(32), nullable=True)
    aadhaar_number = Column(String(32), nullable=True)
    
    # Financial Profile
    annual_income = Column(Float, default=0.0)
    funding_source = Column(String(32), default="HOME_LOAN") # SELF_FUNDED, HOME_LOAN, COMBINATION
    pre_approved_loan_amount = Column(Float, default=0.0)
    
    # CRM Attribution
    original_lead_id = Column(String(64), nullable=True)
    assigned_agent_id = Column(String(64), ForeignKey("users.id"), nullable=True)
    referred_broker_id = Column(String(64), nullable=True)
    status = Column(String(32), default="ACTIVE") # PROSPECT, ACTIVE_BUYER, BOOKED_OWNER, INACTIVE
    
    notes = Column(Text, default="")
    custom_fields = Column(JSON, default=dict)
    created_at = Column(DateTime, default=utc_now)
    updated_at = Column(DateTime, default=utc_now, onupdate=utc_now)

    requirements = relationship("CustomerRequirement", back_populates="customer", cascade="all, delete-orphan")
    timeline_activities = relationship("CustomerTimelineActivity", back_populates="customer", cascade="all, delete-orphan")

class CustomerRequirement(Base):
    __tablename__ = "customer_requirements"

    id = Column(String(64), primary_key=True, default=generate_uuid)
    tenant_id = Column(String(64), ForeignKey("organizations.id"), nullable=False, index=True)
    customer_id = Column(String(64), ForeignKey("customers.id"), nullable=False, index=True)
    property_type = Column(String(64), default="APARTMENT")
    preferred_locations = Column(JSON, default=list) # e.g. ["Whitefield", "Sarjapur Road", "Gachibowli"]
    budget_min = Column(Float, default=0.0)
    budget_max = Column(Float, default=0.0)
    min_bedrooms = Column(Integer, default=2)
    max_bedrooms = Column(Integer, default=3)
    min_carpet_area_sqft = Column(Float, default=800.0)
    max_carpet_area_sqft = Column(Float, default=2000.0)
    preferred_facing = Column(JSON, default=list) # ["EAST", "NORTH", "NORTH_EAST"]
    preferred_floors = Column(String(64), default="MIDDLE_HIGH") # LOW, MIDDLE, HIGH, PENTHOUSE
    possession_timeline_months = Column(Integer, default=12) # Ready to move (0), <6m, <12m, Under construction
    amenity_preferences = Column(JSON, default=list) # ["SWIMMING_POOL", "CLUBHOUSE", "EV_CHARGING"]
    purpose = Column(String(32), default="SELF_USE") # SELF_USE, INVESTMENT, RENTAL_INCOME
    created_at = Column(DateTime, default=utc_now)
    updated_at = Column(DateTime, default=utc_now, onupdate=utc_now)

    customer = relationship("Customer", back_populates="requirements")

class CustomerTimelineActivity(Base):
    __tablename__ = "customer_timeline_activities"

    id = Column(String(64), primary_key=True, default=generate_uuid)
    tenant_id = Column(String(64), ForeignKey("organizations.id"), nullable=False, index=True)
    customer_id = Column(String(64), ForeignKey("customers.id"), nullable=False, index=True)
    event_type = Column(String(64), nullable=False) # REQUIREMENT_UPDATED, PROPERTY_MATCHED, SITE_VISIT_DONE, QUOTATION_GENERATED, UNIT_HELD, BOOKING_SUBMITTED, PAYMENT_RECEIVED, AGREEMENT_SIGNED
    title = Column(String(255), nullable=False)
    description = Column(Text, default="")
    actor_id = Column(String(64), nullable=True)
    actor_name = Column(String(128), default="System")
    metadata_json = Column(JSON, default=dict)
    created_at = Column(DateTime, default=utc_now)

    customer = relationship("Customer", back_populates="timeline_activities")
