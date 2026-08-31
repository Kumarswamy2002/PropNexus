from datetime import datetime, timezone
import uuid
from sqlalchemy import Column, String, Integer, Float, Boolean, DateTime, ForeignKey, JSON
from sqlalchemy.orm import relationship
from backend.app.core.database import Base

def generate_uuid() -> str:
    return str(uuid.uuid4())

def utc_now() -> datetime:
    return datetime.now(timezone.utc)

class PropertyMatch(Base):
    __tablename__ = "property_matches"

    id = Column(String(64), primary_key=True, default=generate_uuid)
    tenant_id = Column(String(64), ForeignKey("organizations.id"), nullable=False, index=True)
    customer_id = Column(String(64), ForeignKey("customers.id"), nullable=False, index=True)
    unit_id = Column(String(64), ForeignKey("property_units.id"), nullable=False, index=True)
    match_score = Column(Float, default=85.0) # 0.0 to 100.0%
    score_breakdown_json = Column(JSON, default=dict)
    is_shortlisted = Column(Boolean, default=False)
    is_rejected = Column(Boolean, default=False)
    created_at = Column(DateTime, default=utc_now)

class SavedProperty(Base):
    __tablename__ = "saved_properties"

    id = Column(String(64), primary_key=True, default=generate_uuid)
    tenant_id = Column(String(64), ForeignKey("organizations.id"), nullable=False, index=True)
    customer_id = Column(String(64), ForeignKey("customers.id"), nullable=False, index=True)
    unit_id = Column(String(64), ForeignKey("property_units.id"), nullable=False, index=True)
    notes = Column(String(512), default="")
    created_at = Column(DateTime, default=utc_now)

class PropertyComparison(Base):
    __tablename__ = "property_comparisons"

    id = Column(String(64), primary_key=True, default=generate_uuid)
    tenant_id = Column(String(64), ForeignKey("organizations.id"), nullable=False, index=True)
    customer_id = Column(String(64), ForeignKey("customers.id"), nullable=False, index=True)
    unit_ids = Column(JSON, default=list) # List of unit IDs compared
    title = Column(String(255), default="My Property Comparison")
    created_at = Column(DateTime, default=utc_now)
