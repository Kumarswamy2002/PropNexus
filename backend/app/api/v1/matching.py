from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session
from pydantic import BaseModel
from typing import Optional, List, Dict, Any
from backend.app.core.database import get_db
from backend.app.models.customer import Customer, CustomerRequirement
from backend.app.models.property import PropertyUnit, Project, Tower
from backend.app.models.matching import PropertyMatch, PropertyComparison
from backend.app.services.matching_service import PropertyMatchingService

router = APIRouter(prefix="/matching", tags=["Algorithmic Property Matching & Comparison"])

class ComparePropertiesRequest(BaseModel):
    unit_ids: List[str]
    customer_id: Optional[str] = None

@router.get("/recommendations/{customer_id}")
def get_customer_recommendations(customer_id: str, db: Session = Depends(get_db)):
    req = db.query(CustomerRequirement).filter(CustomerRequirement.customer_id == customer_id).first()
    if not req:
        # Create a default requirement from customer data or return general recommendations
        customer = db.query(Customer).filter(Customer.id == customer_id).first()
        if not customer:
            raise HTTPException(status_code=404, detail="Customer not found")
        req = CustomerRequirement(
            tenant_id=customer.tenant_id,
            customer_id=customer.id,
            property_type="APARTMENT",
            preferred_locations=["Whitefield"],
            budget_min=10000000.0,
            budget_max=18000000.0,
            min_bedrooms=2,
            max_bedrooms=3
        )
        db.add(req)
        db.commit()

    recommendations = PropertyMatchingService.match_units_for_requirement(db, req, limit=10)
    
    towers_map = {t.id: t.name for t in db.query(Tower).all()}

    return [{
        "unit_id": r["unit"].id,
        "unit_number": r["unit"].unit_number,
        "floor_number": r["unit"].floor_number,
        "unit_type": r["unit"].unit_type,
        "bedrooms": r["unit"].bedrooms,
        "bathrooms": r["unit"].bathrooms,
        "facing": r["unit"].facing,
        "super_builtup_area_sqft": r["unit"].super_builtup_area_sqft,
        "carpet_area_sqft": r["unit"].carpet_area_sqft,
        "base_price": r["unit"].base_price,
        "total_estimated_price": r["unit"].total_estimated_price,
        "status": r["unit"].status,
        "project_id": r["project"].id,
        "project_name": r["project"].name,
        "location_area": r["project"].location_area,
        "tower_name": towers_map.get(r["unit"].tower_id, "Tower"),
        "match_score": r["match_score"],
        "breakdown": r["breakdown"],
        "is_perfect_budget": r["is_perfect_budget"],
        "is_perfect_location": r["is_perfect_location"]
    } for r in recommendations]

@router.post("/compare")
def compare_properties(req: ComparePropertiesRequest, db: Session = Depends(get_db)):
    if not req.unit_ids or len(req.unit_ids) < 2:
        raise HTTPException(status_code=400, detail="Select at least 2 properties to compare")

    units = db.query(PropertyUnit).filter(PropertyUnit.id.in_(req.unit_ids)).all()
    projects_map = {p.id: p for p in db.query(Project).all()}
    towers_map = {t.id: t.name for t in db.query(Tower).all()}

    comparison_data = []
    for u in units:
        proj = projects_map.get(u.project_id)
        comparison_data.append({
            "unit_id": u.id,
            "unit_number": u.unit_number,
            "project_name": proj.name if proj else "N/A",
            "location": proj.location_area if proj else "N/A",
            "tower_name": towers_map.get(u.tower_id, "N/A"),
            "floor_number": u.floor_number,
            "unit_type": u.unit_type,
            "bedrooms": u.bedrooms,
            "bathrooms": u.bathrooms,
            "facing": u.facing,
            "carpet_area_sqft": u.carpet_area_sqft,
            "super_builtup_area_sqft": u.super_builtup_area_sqft,
            "base_rate_sqft": u.base_rate_sqft,
            "plc_rate_sqft": u.plc_rate_sqft,
            "estimated_price": u.total_estimated_price,
            "status": u.status,
            "amenities": proj.amenities if proj else [],
            "possession_date": proj.possession_date.isoformat() if (proj and proj.possession_date) else "Ready"
        })

    return {
        "title": f"Comparing {len(units)} Selected Units",
        "units": comparison_data
    }
