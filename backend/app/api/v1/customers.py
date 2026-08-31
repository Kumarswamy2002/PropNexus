from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session
from pydantic import BaseModel
from typing import Optional, List, Dict, Any
from backend.app.core.database import get_db
from backend.app.models.customer import Customer, CustomerRequirement, CustomerTimelineActivity
from backend.app.models.site_visit import SiteVisit
from backend.app.models.finance import Booking, PaymentTransaction
from backend.app.models.matching import PropertyMatch, SavedProperty
from backend.app.models.property import PropertyUnit, Project
from backend.app.models.organization import User

router = APIRouter(prefix="/customers", tags=["Customer 360 & Profiles"])

class CustomerCreateRequest(BaseModel):
    first_name: str
    last_name: str = ""
    email: Optional[str] = None
    phone: str
    current_address: str = ""
    city: str = "Bangalore"
    occupation: str = ""
    company_name: str = ""
    annual_income: float = 0.0
    funding_source: str = "HOME_LOAN"
    pre_approved_loan_amount: float = 0.0
    assigned_agent_id: Optional[str] = None

class CustomerRequirementRequest(BaseModel):
    property_type: str = "APARTMENT"
    preferred_locations: List[str] = []
    budget_min: float = 0.0
    budget_max: float = 0.0
    min_bedrooms: int = 2
    max_bedrooms: int = 3
    min_carpet_area_sqft: float = 1000.0
    max_carpet_area_sqft: float = 2000.0
    preferred_facing: List[str] = []
    amenity_preferences: List[str] = []
    possession_timeline_months: int = 12

@router.get("")
def list_customers(search: Optional[str] = None, db: Session = Depends(get_db)):
    query = db.query(Customer)
    if search:
        s = f"%{search}%"
        query = query.filter((Customer.first_name.ilike(s)) | (Customer.last_name.ilike(s)) | (Customer.phone.ilike(s)) | (Customer.customer_number.ilike(s)))
    
    customers = query.order_by(Customer.created_at.desc()).all()
    users_map = {u.id: u.full_name for u in db.query(User).all()}

    return [{
        "id": c.id,
        "customer_number": c.customer_number,
        "full_name": f"{c.first_name} {c.last_name}".strip(),
        "first_name": c.first_name,
        "last_name": c.last_name,
        "email": c.email,
        "phone": c.phone,
        "city": c.city,
        "occupation": c.occupation,
        "company_name": c.company_name,
        "annual_income": c.annual_income,
        "funding_source": c.funding_source,
        "pre_approved_loan_amount": c.pre_approved_loan_amount,
        "status": c.status,
        "assigned_agent_id": c.assigned_agent_id,
        "assigned_agent_name": users_map.get(c.assigned_agent_id, "Unassigned"),
        "created_at": c.created_at.isoformat() if c.created_at else None
    } for c in customers]

@router.get("/{customer_id}/360")
def get_customer_360(customer_id: str, db: Session = Depends(get_db)):
    """Unified Customer 360 View aggregating Profile, Requirements, Timeline, Visits, Bookings, and Payments."""
    customer = db.query(Customer).filter(Customer.id == customer_id).first()
    if not customer:
        raise HTTPException(status_code=404, detail="Customer not found")

    requirements = db.query(CustomerRequirement).filter(CustomerRequirement.customer_id == customer.id).all()
    timeline = db.query(CustomerTimelineActivity).filter(CustomerTimelineActivity.customer_id == customer.id).order_by(CustomerTimelineActivity.created_at.desc()).all()
    visits = db.query(SiteVisit).filter(SiteVisit.customer_id == customer.id).order_by(SiteVisit.scheduled_date.desc()).all()
    bookings = db.query(Booking).filter(Booking.customer_id == customer.id).all()
    
    booking_ids = [b.id for b in bookings]
    payments = db.query(PaymentTransaction).filter(PaymentTransaction.booking_id.in_(booking_ids)).all() if booking_ids else []
    
    users_map = {u.id: u.full_name for u in db.query(User).all()}
    projects_map = {p.id: p.name for p in db.query(Project).all()}
    units_map = {u.id: u.unit_number for u in db.query(PropertyUnit).all()}

    return {
        "profile": {
            "id": customer.id,
            "customer_number": customer.customer_number,
            "full_name": f"{customer.first_name} {customer.last_name}".strip(),
            "first_name": customer.first_name,
            "last_name": customer.last_name,
            "email": customer.email,
            "phone": customer.phone,
            "current_address": customer.current_address,
            "city": customer.city,
            "occupation": customer.occupation,
            "company_name": customer.company_name,
            "pan_number": customer.pan_number,
            "aadhaar_number": customer.aadhaar_number,
            "annual_income": customer.annual_income,
            "funding_source": customer.funding_source,
            "pre_approved_loan_amount": customer.pre_approved_loan_amount,
            "status": customer.status,
            "assigned_agent_name": users_map.get(customer.assigned_agent_id, "Unassigned"),
            "notes": customer.notes,
            "created_at": customer.created_at.isoformat() if customer.created_at else None
        },
        "requirements": [{
            "id": r.id,
            "property_type": r.property_type,
            "preferred_locations": r.preferred_locations,
            "budget_min": r.budget_min,
            "budget_max": r.budget_max,
            "min_bedrooms": r.min_bedrooms,
            "max_bedrooms": r.max_bedrooms,
            "min_carpet_area_sqft": r.min_carpet_area_sqft,
            "max_carpet_area_sqft": r.max_carpet_area_sqft,
            "preferred_facing": r.preferred_facing,
            "amenity_preferences": r.amenity_preferences,
            "possession_timeline_months": r.possession_timeline_months,
            "purpose": r.purpose
        } for r in requirements],
        "timeline": [{
            "id": t.id,
            "event_type": t.event_type,
            "title": t.title,
            "description": t.description,
            "actor_name": t.actor_name,
            "created_at": t.created_at.isoformat() if t.created_at else None
        } for t in timeline],
        "site_visits": [{
            "id": v.id,
            "visit_number": v.visit_number,
            "project_name": projects_map.get(v.project_id, "Project"),
            "preferred_unit": units_map.get(v.preferred_unit_id, "N/A"),
            "scheduled_date": v.scheduled_date.isoformat() if v.scheduled_date else None,
            "status": v.status,
            "feedback_rating": v.feedback_rating,
            "interest_level": v.customer_interest_level,
            "feedback_notes": v.feedback_notes
        } for v in visits],
        "bookings": [{
            "id": b.id,
            "booking_number": b.booking_number,
            "project_name": projects_map.get(b.project_id, "Project"),
            "unit_number": units_map.get(b.unit_id, "Unit"),
            "grand_total_price": b.grand_total_price,
            "total_amount_paid": b.total_amount_paid,
            "outstanding_balance": b.outstanding_balance,
            "status": b.status,
            "agreement_signed_date": b.agreement_signed_date.isoformat() if b.agreement_signed_date else None
        } for b in bookings],
        "payments": [{
            "id": p.id,
            "transaction_number": p.transaction_number,
            "amount": p.amount,
            "payment_mode": p.payment_mode,
            "status": p.status,
            "receipt_number": p.receipt_number,
            "transaction_date": p.transaction_date.isoformat() if p.transaction_date else None
        } for p in payments]
    }

@router.post("/{customer_id}/requirements")
def update_customer_requirements(customer_id: str, req: CustomerRequirementRequest, db: Session = Depends(get_db)):
    customer = db.query(Customer).filter(Customer.id == customer_id).first()
    if not customer:
        raise HTTPException(status_code=404, detail="Customer not found")

    existing_req = db.query(CustomerRequirement).filter(CustomerRequirement.customer_id == customer.id).first()
    if existing_req:
        existing_req.property_type = req.property_type
        existing_req.preferred_locations = req.preferred_locations
        existing_req.budget_min = req.budget_min
        existing_req.budget_max = req.budget_max
        existing_req.min_bedrooms = req.min_bedrooms
        existing_req.max_bedrooms = req.max_bedrooms
        existing_req.min_carpet_area_sqft = req.min_carpet_area_sqft
        existing_req.max_carpet_area_sqft = req.max_carpet_area_sqft
        existing_req.preferred_facing = req.preferred_facing
        existing_req.amenity_preferences = req.amenity_preferences
        existing_req.possession_timeline_months = req.possession_timeline_months
    else:
        new_req = CustomerRequirement(
            tenant_id=customer.tenant_id,
            customer_id=customer.id,
            property_type=req.property_type,
            preferred_locations=req.preferred_locations,
            budget_min=req.budget_min,
            budget_max=req.budget_max,
            min_bedrooms=req.min_bedrooms,
            max_bedrooms=req.max_bedrooms,
            min_carpet_area_sqft=req.min_carpet_area_sqft,
            max_carpet_area_sqft=req.max_carpet_area_sqft,
            preferred_facing=req.preferred_facing,
            amenity_preferences=req.amenity_preferences,
            possession_timeline_months=req.possession_timeline_months
        )
        db.add(new_req)

    # Log timeline
    timeline = CustomerTimelineActivity(
        tenant_id=customer.tenant_id,
        customer_id=customer.id,
        event_type="REQUIREMENT_UPDATED",
        title="Customer Housing Requirements Profile Refined",
        description=f"Updated budget target: ₹{req.budget_max:,.0f} | Preferred: {', '.join(req.preferred_locations or ['City wide'])}",
        actor_name="Agent / Customer"
    )
    db.add(timeline)
    db.commit()

    return {"message": "Customer requirements updated successfully"}
