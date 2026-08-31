from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session
from pydantic import BaseModel
from typing import Optional, List, Dict, Any
from datetime import datetime, timezone
import random
from backend.app.core.database import get_db
from backend.app.models.finance import Booking, PaymentMilestone, PaymentTransaction
from backend.app.models.property import PropertyUnit, Project
from backend.app.models.customer import Customer, CustomerTimelineActivity
from backend.app.models.organization import User
from backend.app.models.partner import BrokerPartner
from backend.app.services.pricing_service import PricingEngineService
from backend.app.services.finance_service import FinanceMilestoneService
from backend.app.services.inventory_service import InventoryService
from backend.app.services.commission_service import CommissionCalculationService
from backend.app.services.workflow_service import AuditLoggingService

router = APIRouter(prefix="/bookings", tags=["Booking Management & Cost Sheet Builder"])

class QuotationRequest(BaseModel):
    unit_id: str
    discount_amount: float = 0.0
    custom_parking_count: int = 1

class CreateBookingRequest(BaseModel):
    customer_id: str
    unit_id: str
    discount_amount: float = 0.0
    custom_parking_count: int = 1
    booking_token_amount: float = 500000.0
    referred_broker_id: Optional[str] = None
    assigned_agent_id: Optional[str] = None
    notes: str = ""

@router.post("/quotation")
def generate_quotation(req: QuotationRequest, db: Session = Depends(get_db)):
    """Computes exact itemized price breakdown (Base, PLC, Floor rise, Car parking, Club, GST, Stamp duty)."""
    unit = db.query(PropertyUnit).filter(PropertyUnit.id == req.unit_id).first()
    if not unit:
        raise HTTPException(status_code=404, detail="Unit not found")
    
    project = unit.project or db.query(Project).filter(Project.id == unit.project_id).first()
    cost_sheet = PricingEngineService.calculate_cost_sheet(
        unit=unit,
        project=project,
        discount_amount=req.discount_amount,
        custom_parking_count=req.custom_parking_count
    )
    return cost_sheet

@router.get("")
def list_bookings(
    status: Optional[str] = None,
    customer_id: Optional[str] = None,
    project_id: Optional[str] = None,
    db: Session = Depends(get_db)
):
    query = db.query(Booking)
    if status:
        query = query.filter(Booking.status == status)
    if customer_id:
        query = query.filter(Booking.customer_id == customer_id)
    if project_id:
        query = query.filter(Booking.project_id == project_id)

    bookings = query.order_by(Booking.created_at.desc()).all()
    customers_map = {c.id: f"{c.first_name} {c.last_name}".strip() for c in db.query(Customer).all()}
    projects_map = {p.id: p.name for p in db.query(Project).all()}
    units_map = {u.id: u.unit_number for u in db.query(PropertyUnit).all()}
    users_map = {u.id: u.full_name for u in db.query(User).all()}

    return [{
        "id": b.id,
        "booking_number": b.booking_number,
        "customer_id": b.customer_id,
        "customer_name": customers_map.get(b.customer_id, "Customer"),
        "project_id": b.project_id,
        "project_name": projects_map.get(b.project_id, "Project"),
        "unit_id": b.unit_id,
        "unit_number": units_map.get(b.unit_id, "Unit"),
        "assigned_agent_id": b.assigned_agent_id,
        "assigned_agent_name": users_map.get(b.assigned_agent_id, "Agent"),
        "net_taxable_amount": b.net_taxable_amount,
        "gst_tax_amount": b.gst_tax_amount,
        "grand_total_price": b.grand_total_price,
        "booking_token_amount": b.booking_token_amount,
        "total_amount_paid": b.total_amount_paid,
        "outstanding_balance": b.outstanding_balance,
        "status": b.status,
        "created_at": b.created_at.isoformat() if b.created_at else None
    } for b in bookings]

@router.get("/{booking_id}")
def get_booking_details(booking_id: str, db: Session = Depends(get_db)):
    booking = db.query(Booking).filter(Booking.id == booking_id).first()
    if not booking:
        raise HTTPException(status_code=404, detail="Booking not found")

    milestones = db.query(PaymentMilestone).filter(PaymentMilestone.booking_id == booking.id).order_by(PaymentMilestone.sequence_order.asc()).all()
    transactions = db.query(PaymentTransaction).filter(PaymentTransaction.booking_id == booking.id).order_by(PaymentTransaction.transaction_date.desc()).all()
    
    customers_map = {c.id: f"{c.first_name} {c.last_name}".strip() for c in db.query(Customer).all()}
    projects_map = {p.id: p.name for p in db.query(Project).all()}
    units_map = {u.id: u.unit_number for u in db.query(PropertyUnit).all()}
    users_map = {u.id: u.full_name for u in db.query(User).all()}

    return {
        "booking": {
            "id": booking.id,
            "booking_number": booking.booking_number,
            "customer_id": booking.customer_id,
            "customer_name": customers_map.get(booking.customer_id, "Customer"),
            "project_id": booking.project_id,
            "project_name": projects_map.get(booking.project_id, "Project"),
            "unit_id": booking.unit_id,
            "unit_number": units_map.get(booking.unit_id, "Unit"),
            "assigned_agent_name": users_map.get(booking.assigned_agent_id, "Agent"),
            "base_price": booking.base_price,
            "plc_charges": booking.plc_charges,
            "floor_rise_charges": booking.floor_rise_charges,
            "car_parking_charges": booking.car_parking_charges,
            "clubhouse_charges": booking.clubhouse_charges,
            "discount_amount": booking.discount_amount,
            "net_taxable_amount": booking.net_taxable_amount,
            "gst_tax_amount": booking.gst_tax_amount,
            "stamp_duty_estimate": booking.stamp_duty_estimate,
            "grand_total_price": booking.grand_total_price,
            "booking_token_amount": booking.booking_token_amount,
            "total_amount_paid": booking.total_amount_paid,
            "outstanding_balance": booking.outstanding_balance,
            "status": booking.status,
            "agreement_signed_date": booking.agreement_signed_date.isoformat() if booking.agreement_signed_date else None,
            "allotment_letter_url": booking.allotment_letter_url,
            "created_at": booking.created_at.isoformat() if booking.created_at else None
        },
        "milestones": [{
            "id": m.id,
            "name": m.milestone_name,
            "sequence": m.sequence_order,
            "percentage": m.percentage,
            "due_amount": m.due_amount,
            "paid_amount": m.paid_amount,
            "due_date": m.due_date.isoformat() if m.due_date else None,
            "status": m.status
        } for m in milestones],
        "transactions": [{
            "id": t.id,
            "transaction_number": t.transaction_number,
            "amount": t.amount,
            "payment_mode": t.payment_mode,
            "payment_reference": t.payment_reference,
            "bank_name": t.bank_name,
            "status": t.status,
            "receipt_number": t.receipt_number,
            "receipt_url": t.receipt_url,
            "transaction_date": t.transaction_date.isoformat() if t.transaction_date else None
        } for t in transactions]
    }

@router.post("")
def create_booking(req: CreateBookingRequest, db: Session = Depends(get_db)):
    unit = db.query(PropertyUnit).filter(PropertyUnit.id == req.unit_id).first()
    if not unit:
        raise HTTPException(status_code=404, detail="Unit not found")
    if unit.status in ["BOOKED", "SOLD"]:
        raise HTTPException(status_code=400, detail="Unit is already booked or sold")

    customer = db.query(Customer).filter(Customer.id == req.customer_id).first()
    if not customer:
        raise HTTPException(status_code=404, detail="Customer not found")

    project = unit.project or db.query(Project).filter(Project.id == unit.project_id).first()
    agent_id = req.assigned_agent_id or customer.assigned_agent_id or "usr-agent-rahul"

    # Compute cost sheet
    cost = PricingEngineService.calculate_cost_sheet(
        unit=unit,
        project=project,
        discount_amount=req.discount_amount,
        custom_parking_count=req.custom_parking_count
    )

    booking_num = f"BK-2026-{random.randint(1000, 9999)}"
    booking = Booking(
        tenant_id=customer.tenant_id,
        booking_number=booking_num,
        customer_id=customer.id,
        project_id=project.id,
        unit_id=unit.id,
        assigned_agent_id=agent_id,
        referred_broker_id=req.referred_broker_id or customer.referred_broker_id,
        base_price=cost["base_amount"],
        plc_charges=cost["plc_amount"],
        floor_rise_charges=cost["floor_rise_amount"],
        car_parking_charges=cost["parking_charges"],
        clubhouse_charges=cost["clubhouse_charges"],
        other_statutory_charges=cost["statutory_infra_charges"],
        discount_amount=cost["discount_amount"],
        net_taxable_amount=cost["net_taxable_amount"],
        gst_tax_amount=cost["gst_amount"],
        stamp_duty_estimate=cost["stamp_duty_estimate"],
        grand_total_price=cost["grand_total"],
        booking_token_amount=req.booking_token_amount,
        total_amount_paid=req.booking_token_amount,
        outstanding_balance=round(cost["grand_total"] - req.booking_token_amount, 2),
        status="CONFIRMED",
        payment_schedule_type="CONSTRUCTION_LINKED",
        agreement_signed_date=datetime.now(timezone.utc),
        allotment_letter_url=f"/api/v1/documents/allotments/ALLOT-{booking_num}.pdf",
        notes=req.notes
    )
    db.add(booking)
    db.commit()
    db.refresh(booking)

    # Transition unit to BOOKED
    InventoryService.mark_booked(db, unit.id)

    # Generate CLP Payment Milestones
    FinanceMilestoneService.generate_milestones_for_booking(db, booking)

    # Record Initial Token Payment Transaction
    if req.booking_token_amount > 0:
        FinanceMilestoneService.record_payment(
            db=db,
            booking=booking,
            amount=req.booking_token_amount,
            payment_mode="NEFT_RTGS",
            payment_reference=f"RTGS-{random.randint(100000, 999999)}",
            bank_name="HDFC Bank",
            recorded_by_user_id=agent_id
        )

    # Calculate Broker Commission if referred
    if booking.referred_broker_id:
        broker = db.query(BrokerPartner).filter(BrokerPartner.id == booking.referred_broker_id).first()
        if broker:
            CommissionCalculationService.calculate_and_create_broker_commission(db, booking, broker)

    # Log Customer Timeline
    timeline = CustomerTimelineActivity(
        tenant_id=customer.tenant_id,
        customer_id=customer.id,
        event_type="BOOKING_CONFIRMED",
        title=f"Unit {unit.unit_number} Booked Successfully ({project.name})",
        description=f"Booking Number: {booking.booking_number}. Agreement Value: ₹{booking.grand_total_price:,.2f}",
        actor_name="Sales Team"
    )
    db.add(timeline)

    # Log Audit
    AuditLoggingService.log(
        db, tenant_id=customer.tenant_id,
        action="BOOKING_CREATED",
        entity_type="Booking",
        entity_id=booking.id,
        user_id=agent_id,
        new_value={"booking_number": booking.booking_number, "grand_total": booking.grand_total_price, "unit_id": unit.id}
    )

    db.commit()
    return {
        "message": "Booking created successfully",
        "booking_id": booking.id,
        "booking_number": booking.booking_number,
        "grand_total_price": booking.grand_total_price,
        "allotment_letter_url": booking.allotment_letter_url
    }
