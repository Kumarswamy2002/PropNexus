from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session
from pydantic import BaseModel
from typing import Optional, List, Dict, Any
from datetime import datetime, timezone
import random
from backend.app.core.database import get_db
from backend.app.models.partner import BrokerPartner, CommissionRecord
from backend.app.models.lead import Lead
from backend.app.models.finance import Booking
from backend.app.services.lead_service import LeadScoringService

router = APIRouter(prefix="/partners", tags=["Broker & Channel Partner Hub"])

class PartnerSubmitLeadRequest(BaseModel):
    partner_id: str
    first_name: str
    last_name: str = ""
    email: Optional[str] = None
    phone: str
    city: str = "Bangalore"
    property_interest: Optional[str] = None
    property_type: str = "APARTMENT"
    budget_min: float = 0.0
    budget_max: float = 0.0
    preferred_location: str = ""
    notes: str = ""

@router.get("/brokers")
def list_brokers(db: Session = Depends(get_db)):
    brokers = db.query(BrokerPartner).all()
    return [{
        "id": b.id,
        "partner_code": b.partner_code,
        "company_name": b.company_name,
        "contact_person": b.contact_person,
        "email": b.email,
        "phone": b.phone,
        "rera_broker_id": b.rera_broker_id,
        "tier": b.tier,
        "commission_percentage": b.commission_percentage,
        "total_leads_submitted": b.total_leads_submitted,
        "total_bookings_closed": b.total_bookings_closed,
        "total_commission_earned": b.total_commission_earned,
        "total_commission_paid": b.total_commission_paid,
        "status": b.status
    } for b in brokers]

@router.get("/portal/{partner_id}")
def get_partner_portal_dashboard(partner_id: str, db: Session = Depends(get_db)):
    broker = db.query(BrokerPartner).filter(BrokerPartner.id == partner_id).first()
    if not broker:
        # Fallback to first broker
        broker = db.query(BrokerPartner).first()
        if not broker:
            raise HTTPException(status_code=404, detail="Broker not found")

    leads = db.query(Lead).filter(Lead.referred_broker_id == broker.id).all()
    bookings = db.query(Booking).filter(Booking.referred_broker_id == broker.id).all()
    commissions = db.query(CommissionRecord).filter(CommissionRecord.beneficiary_id == broker.id).all()

    return {
        "partner": {
            "id": broker.id,
            "partner_code": broker.partner_code,
            "company_name": broker.company_name,
            "contact_person": broker.contact_person,
            "tier": broker.tier,
            "commission_rate": broker.commission_percentage,
            "total_leads": len(leads),
            "total_bookings": len(bookings),
            "total_earned": broker.total_commission_earned,
            "total_paid": broker.total_commission_paid,
            "pending_payout": max(0.0, (broker.total_commission_earned or 0.0) - (broker.total_commission_paid or 0.0))
        },
        "submitted_leads": [{
            "id": l.id,
            "lead_number": l.lead_number,
            "name": f"{l.first_name} {l.last_name}".strip(),
            "phone": l.phone,
            "status": l.status,
            "score": l.score,
            "property_interest": l.property_interest,
            "created_at": l.created_at.isoformat() if l.created_at else None
        } for l in leads],
        "commissions": [{
            "id": c.id,
            "record_number": c.record_number,
            "deal_value": c.deal_value,
            "commission_amount": c.total_commission_amount,
            "net_payable": c.net_payable_amount,
            "status": c.status
        } for c in commissions]
    }

@router.post("/leads")
def partner_submit_lead(req: PartnerSubmitLeadRequest, db: Session = Depends(get_db)):
    broker = db.query(BrokerPartner).filter(BrokerPartner.id == req.partner_id).first()
    if not broker:
        raise HTTPException(status_code=404, detail="Broker partner not found")

    lead_num = f"PN-{random.randint(10000, 99999)}"
    lead = Lead(
        tenant_id=broker.tenant_id,
        lead_number=lead_num,
        first_name=req.first_name,
        last_name=req.last_name,
        email=req.email,
        phone=req.phone,
        city=req.city,
        source="BROKER",
        referred_broker_id=broker.id,
        property_interest=req.property_interest,
        property_type=req.property_type,
        budget_min=req.budget_min,
        budget_max=req.budget_max,
        preferred_location=req.preferred_location,
        status="NEW",
        notes=f"Referred by Partner: {broker.company_name} ({broker.partner_code}). {req.notes}"
    )

    # Dynamic Scoring with broker factor
    score, category, breakdown = LeadScoringService.calculate_score(lead)
    lead.score = score
    lead.category = category
    lead.score_breakdown_json = breakdown

    db.add(lead)
    broker.total_leads_submitted = (broker.total_leads_submitted or 0) + 1
    db.commit()
    db.refresh(lead)

    return {"message": "Lead submitted successfully", "lead_number": lead.lead_number, "score": score, "category": category}
