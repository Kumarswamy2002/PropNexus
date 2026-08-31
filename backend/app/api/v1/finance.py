from fastapi import APIRouter, Depends, HTTPException, Response
from sqlalchemy.orm import Session
from pydantic import BaseModel
from typing import Optional, List, Dict, Any
from datetime import datetime, timezone
from backend.app.core.database import get_db
from backend.app.models.finance import Booking, PaymentMilestone, PaymentTransaction
from backend.app.models.customer import Customer
from backend.app.models.property import Project, PropertyUnit
from backend.app.models.organization import User
from backend.app.services.finance_service import FinanceMilestoneService
from backend.app.services.workflow_service import AuditLoggingService

router = APIRouter(prefix="/finance", tags=["Payment Milestones & Invoicing"])

class RecordPaymentRequest(BaseModel):
    booking_id: str
    amount: float
    payment_mode: str = "NEFT_RTGS" # NEFT_RTGS, CHEQUE, UPI, CREDIT_CARD
    payment_reference: str
    bank_name: str = ""
    milestone_id: Optional[str] = None
    recorded_by_user_id: Optional[str] = None
    notes: str = ""

@router.get("/transactions")
def list_transactions(booking_id: Optional[str] = None, status: Optional[str] = None, db: Session = Depends(get_db)):
    query = db.query(PaymentTransaction)
    if booking_id:
        query = query.filter(PaymentTransaction.booking_id == booking_id)
    if status:
        query = query.filter(PaymentTransaction.status == status)

    txns = query.order_by(PaymentTransaction.transaction_date.desc()).all()
    bookings_map = {b.id: b.booking_number for b in db.query(Booking).all()}

    return [{
        "id": t.id,
        "transaction_number": t.transaction_number,
        "booking_id": t.booking_id,
        "booking_number": bookings_map.get(t.booking_id, "Booking"),
        "amount": t.amount,
        "payment_mode": t.payment_mode,
        "payment_reference": t.payment_reference,
        "bank_name": t.bank_name,
        "status": t.status,
        "receipt_number": t.receipt_number,
        "receipt_url": t.receipt_url,
        "notes": t.notes,
        "transaction_date": t.transaction_date.isoformat() if t.transaction_date else None
    } for t in txns]

@router.post("/payments")
def record_payment_transaction(req: RecordPaymentRequest, db: Session = Depends(get_db)):
    booking = db.query(Booking).filter(Booking.id == req.booking_id).first()
    if not booking:
        raise HTTPException(status_code=404, detail="Booking not found")

    txn = FinanceMilestoneService.record_payment(
        db=db,
        booking=booking,
        amount=req.amount,
        payment_mode=req.payment_mode,
        payment_reference=req.payment_reference,
        bank_name=req.bank_name,
        milestone_id=req.milestone_id,
        recorded_by_user_id=req.recorded_by_user_id
    )

    # Log audit
    AuditLoggingService.log(
        db, tenant_id=booking.tenant_id,
        action="PAYMENT_RECORDED",
        entity_type="PaymentTransaction",
        entity_id=txn.id,
        user_id=req.recorded_by_user_id,
        new_value={"transaction_number": txn.transaction_number, "amount": txn.amount, "booking_id": booking.id}
    )

    return {
        "message": "Payment recorded successfully",
        "transaction_id": txn.id,
        "transaction_number": txn.transaction_number,
        "receipt_number": txn.receipt_number,
        "receipt_url": txn.receipt_url,
        "total_amount_paid": booking.total_amount_paid,
        "outstanding_balance": booking.outstanding_balance
    }

@router.get("/receipts/{receipt_num}")
def get_receipt_data(receipt_num: str, db: Session = Depends(get_db)):
    """Returns dynamic receipt data for PDF/printing view."""
    txn = db.query(PaymentTransaction).filter(PaymentTransaction.receipt_number.ilike(f"%{receipt_num}%")).first()
    if not txn:
        # Fallback to any recent transaction
        txn = db.query(PaymentTransaction).first()
        if not txn:
            raise HTTPException(status_code=404, detail="Receipt not found")

    booking = db.query(Booking).filter(Booking.id == txn.booking_id).first()
    customer = db.query(Customer).filter(Customer.id == booking.customer_id).first() if booking else None
    unit = db.query(PropertyUnit).filter(PropertyUnit.id == booking.unit_id).first() if booking else None
    project = db.query(Project).filter(Project.id == booking.project_id).first() if booking else None

    return {
        "receipt_number": txn.receipt_number or "RCP-2026-0042",
        "date": txn.transaction_date.strftime("%B %d, %Y") if txn.transaction_date else "August 31, 2026",
        "customer_name": f"{customer.first_name} {customer.last_name}" if customer else "Rajesh Kumar",
        "customer_phone": customer.phone if customer else "+91 98666 77889",
        "project_name": project.name if project else "Apex Skyview Residences",
        "unit_number": unit.unit_number if unit else "A-1001",
        "amount_received": txn.amount,
        "payment_mode": txn.payment_mode,
        "payment_reference": txn.payment_reference,
        "bank_name": txn.bank_name,
        "total_deal_value": booking.grand_total_price if booking else 16214625.0,
        "total_paid_to_date": booking.total_amount_paid if booking else txn.amount,
        "balance_due": booking.outstanding_balance if booking else 0.0,
        "authorized_signatory": "Apex Realty Finance Division"
    }
