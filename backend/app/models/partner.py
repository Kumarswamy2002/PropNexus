from datetime import datetime, timezone
import uuid
from sqlalchemy import Column, String, Integer, Float, Boolean, DateTime, Text, ForeignKey, JSON
from sqlalchemy.orm import relationship
from backend.app.core.database import Base

def generate_uuid() -> str:
    return str(uuid.uuid4())

def utc_now() -> datetime:
    return datetime.now(timezone.utc)

class BrokerPartner(Base):
    __tablename__ = "broker_partners"

    id = Column(String(64), primary_key=True, default=generate_uuid)
    tenant_id = Column(String(64), ForeignKey("organizations.id"), nullable=False, index=True)
    user_id = Column(String(64), ForeignKey("users.id"), nullable=True) # Linked login user
    partner_code = Column(String(32), unique=True, index=True, nullable=False) # e.g. BRK-8812
    company_name = Column(String(255), nullable=False)
    contact_person = Column(String(128), nullable=False)
    email = Column(String(255), index=True, nullable=False)
    phone = Column(String(32), index=True, nullable=False)
    rera_broker_id = Column(String(128), nullable=True)
    tier = Column(String(32), default="SILVER") # SILVER, GOLD, PLATINUM, DIAMOND
    commission_percentage = Column(Float, default=2.0) # Base 2.0%
    bank_account_number = Column(String(64), nullable=True)
    bank_ifsc = Column(String(32), nullable=True)
    pan_number = Column(String(32), nullable=True)
    total_leads_submitted = Column(Integer, default=0)
    total_bookings_closed = Column(Integer, default=0)
    total_commission_earned = Column(Float, default=0.0)
    total_commission_paid = Column(Float, default=0.0)
    status = Column(String(32), default="ACTIVE") # ACTIVE, SUSPENDED, PENDING_KYC
    created_at = Column(DateTime, default=utc_now)
    updated_at = Column(DateTime, default=utc_now, onupdate=utc_now)

class CommissionRecord(Base):
    __tablename__ = "commission_records"

    id = Column(String(64), primary_key=True, default=generate_uuid)
    tenant_id = Column(String(64), ForeignKey("organizations.id"), nullable=False, index=True)
    record_number = Column(String(32), unique=True, index=True, nullable=False) # e.g. COM-2026-102
    booking_id = Column(String(64), ForeignKey("bookings.id"), nullable=False, index=True)
    beneficiary_type = Column(String(32), default="BROKER") # BROKER, SALES_AGENT, SALES_MANAGER
    beneficiary_id = Column(String(64), nullable=False, index=True) # BrokerPartner ID or User ID
    beneficiary_name = Column(String(128), nullable=False)
    
    deal_value = Column(Float, default=0.0)
    commission_rate_percentage = Column(Float, default=2.0)
    total_commission_amount = Column(Float, default=0.0)
    tds_deduction_percentage = Column(Float, default=5.0) # 5% TDS
    tds_amount = Column(Float, default=0.0)
    net_payable_amount = Column(Float, default=0.0)
    paid_amount = Column(Float, default=0.0)
    pending_amount = Column(Float, default=0.0)
    
    status = Column(String(32), default="APPROVED", index=True) # PENDING_APPROVAL, APPROVED, PARTIALLY_DISBURSED, FULLY_PAID, ON_HOLD
    approved_by_user_id = Column(String(64), nullable=True)
    notes = Column(Text, default="")
    created_at = Column(DateTime, default=utc_now)
    updated_at = Column(DateTime, default=utc_now, onupdate=utc_now)
