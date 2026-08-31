from datetime import datetime, timezone
import uuid
from sqlalchemy import Column, String, Integer, Float, Boolean, DateTime, Text, ForeignKey, JSON
from sqlalchemy.orm import relationship
from backend.app.core.database import Base

def generate_uuid() -> str:
    return str(uuid.uuid4())

def utc_now() -> datetime:
    return datetime.now(timezone.utc)

class Booking(Base):
    __tablename__ = "bookings"

    id = Column(String(64), primary_key=True, default=generate_uuid)
    tenant_id = Column(String(64), ForeignKey("organizations.id"), nullable=False, index=True)
    booking_number = Column(String(32), unique=True, index=True, nullable=False) # e.g. BK-2026-0042
    customer_id = Column(String(64), ForeignKey("customers.id"), nullable=False, index=True)
    project_id = Column(String(64), ForeignKey("projects.id"), nullable=False, index=True)
    unit_id = Column(String(64), ForeignKey("property_units.id"), nullable=False, index=True)
    assigned_agent_id = Column(String(64), ForeignKey("users.id"), nullable=False, index=True)
    referred_broker_id = Column(String(64), nullable=True)
    
    # Financial Breakdown
    base_price = Column(Float, default=0.0)
    plc_charges = Column(Float, default=0.0)
    floor_rise_charges = Column(Float, default=0.0)
    car_parking_charges = Column(Float, default=0.0)
    clubhouse_charges = Column(Float, default=0.0)
    other_statutory_charges = Column(Float, default=0.0) # Electricity, water, generator
    discount_amount = Column(Float, default=0.0)
    net_taxable_amount = Column(Float, default=0.0)
    gst_tax_amount = Column(Float, default=0.0)
    stamp_duty_estimate = Column(Float, default=0.0)
    grand_total_price = Column(Float, default=0.0)
    
    # Booking Progress
    booking_token_amount = Column(Float, default=0.0) # Token to initiate hold / booking
    total_amount_paid = Column(Float, default=0.0)
    outstanding_balance = Column(Float, default=0.0)
    
    # Status & Workflow
    status = Column(String(32), default="HOLD", index=True) # HOLD, CONFIRMED, AGREEMENT_SIGNED, ALLOTTED, CANCELLED, REFUNDED
    hold_expires_at = Column(DateTime, nullable=True)
    payment_schedule_type = Column(String(32), default="CONSTRUCTION_LINKED") # CONSTRUCTION_LINKED, DOWN_PAYMENT, TIME_LINKED
    agreement_signed_date = Column(DateTime, nullable=True)
    allotment_letter_url = Column(String(512), nullable=True)
    cancellation_reason = Column(String(255), nullable=True)
    notes = Column(Text, default="")
    created_at = Column(DateTime, default=utc_now)
    updated_at = Column(DateTime, default=utc_now, onupdate=utc_now)

    milestones = relationship("PaymentMilestone", back_populates="booking", cascade="all, delete-orphan")
    transactions = relationship("PaymentTransaction", back_populates="booking", cascade="all, delete-orphan")

class PaymentMilestone(Base):
    __tablename__ = "payment_milestones"

    id = Column(String(64), primary_key=True, default=generate_uuid)
    tenant_id = Column(String(64), ForeignKey("organizations.id"), nullable=False, index=True)
    booking_id = Column(String(64), ForeignKey("bookings.id"), nullable=False, index=True)
    milestone_name = Column(String(128), nullable=False) # e.g. "On Booking (Token)", "On Agreement (10%)", "On Plinth Completion (15%)"
    sequence_order = Column(Integer, default=1)
    percentage = Column(Float, default=10.0) # 10.0%
    due_amount = Column(Float, default=0.0)
    paid_amount = Column(Float, default=0.0)
    due_date = Column(DateTime, nullable=True)
    status = Column(String(32), default="UPCOMING", index=True) # UPCOMING, DUE, PARTIALLY_PAID, PAID, OVERDUE
    construction_event = Column(String(128), nullable=True) # e.g. "TOWER_A_SLAB_5"
    created_at = Column(DateTime, default=utc_now)

    booking = relationship("Booking", back_populates="milestones")

class PaymentTransaction(Base):
    __tablename__ = "payment_transactions"

    id = Column(String(64), primary_key=True, default=generate_uuid)
    tenant_id = Column(String(64), ForeignKey("organizations.id"), nullable=False, index=True)
    transaction_number = Column(String(32), unique=True, index=True, nullable=False) # TXN-78901
    booking_id = Column(String(64), ForeignKey("bookings.id"), nullable=False, index=True)
    milestone_id = Column(String(64), ForeignKey("payment_milestones.id"), nullable=True)
    amount = Column(Float, nullable=False)
    payment_mode = Column(String(32), default="NEFT_RTGS") # NEFT_RTGS, CHEQUE, UPI, CREDIT_CARD, WIRE_TRANSFER
    payment_reference = Column(String(128), nullable=False) # Cheque # or UTR #
    bank_name = Column(String(128), default="")
    transaction_date = Column(DateTime, default=utc_now)
    status = Column(String(32), default="VERIFIED", index=True) # PENDING, VERIFIED, BOUNCED, REFUNDED
    receipt_number = Column(String(64), nullable=True)
    receipt_url = Column(String(512), nullable=True)
    recorded_by_user_id = Column(String(64), nullable=True)
    notes = Column(Text, default="")
    created_at = Column(DateTime, default=utc_now)

    booking = relationship("Booking", back_populates="transactions")
