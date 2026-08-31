from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session
from pydantic import BaseModel
from typing import Optional, List, Dict, Any
from backend.app.core.database import get_db
from backend.app.models.partner import CommissionRecord, BrokerPartner
from backend.app.models.finance import Booking
from backend.app.services.workflow_service import AuditLoggingService

router = APIRouter(prefix="/commissions", tags=["Commission Management & Payouts"])

class DisburseCommissionRequest(BaseModel):
    amount: float
    notes: str = ""
    approved_by_user_id: Optional[str] = None

@router.get("")
def list_commissions(
    beneficiary_type: Optional[str] = None,
    beneficiary_id: Optional[str] = None,
    status: Optional[str] = None,
    db: Session = Depends(get_db)
):
    query = db.query(CommissionRecord)
    if beneficiary_type:
        query = query.filter(CommissionRecord.beneficiary_type == beneficiary_type)
    if beneficiary_id:
        query = query.filter(CommissionRecord.beneficiary_id == beneficiary_id)
    if status:
        query = query.filter(CommissionRecord.status == status)

    records = query.order_by(CommissionRecord.created_at.desc()).all()
    bookings_map = {b.id: b.booking_number for b in db.query(Booking).all()}

    return [{
        "id": r.id,
        "record_number": r.record_number,
        "booking_id": r.booking_id,
        "booking_number": bookings_map.get(r.booking_id, "Booking"),
        "beneficiary_type": r.beneficiary_type,
        "beneficiary_name": r.beneficiary_name,
        "deal_value": r.deal_value,
        "commission_rate_percentage": r.commission_rate_percentage,
        "total_commission_amount": r.total_commission_amount,
        "tds_amount": r.tds_amount,
        "net_payable_amount": r.net_payable_amount,
        "paid_amount": r.paid_amount,
        "pending_amount": r.pending_amount,
        "status": r.status,
        "notes": r.notes,
        "created_at": r.created_at.isoformat() if r.created_at else None
    } for r in records]

@router.post("/{record_id}/disburse")
def disburse_payout(record_id: str, req: DisburseCommissionRequest, db: Session = Depends(get_db)):
    rec = db.query(CommissionRecord).filter(CommissionRecord.id == record_id).first()
    if not rec:
        raise HTTPException(status_code=404, detail="Commission record not found")

    rec.paid_amount = round((rec.paid_amount or 0.0) + req.amount, 2)
    rec.pending_amount = max(0.0, round(rec.net_payable_amount - rec.paid_amount, 2))
    
    if rec.pending_amount <= 0:
        rec.status = "FULLY_PAID"
    else:
        rec.status = "PARTIALLY_DISBURSED"

    if rec.beneficiary_type == "BROKER":
        broker = db.query(BrokerPartner).filter(BrokerPartner.id == rec.beneficiary_id).first()
        if broker:
            broker.total_commission_paid = round((broker.total_commission_paid or 0.0) + req.amount, 2)

    # Log audit
    AuditLoggingService.log(
        db, tenant_id=rec.tenant_id,
        action="COMMISSION_DISBURSED",
        entity_type="CommissionRecord",
        entity_id=rec.id,
        user_id=req.approved_by_user_id,
        new_value={"disbursed_amount": req.amount, "status": rec.status, "remaining": rec.pending_amount}
    )

    db.commit()
    return {"message": "Commission disbursed successfully", "status": rec.status, "pending_amount": rec.pending_amount}
