from typing import List, Dict, Any, Optional
from sqlalchemy.orm import Session
from backend.app.models.customer import CustomerRequirement
from backend.app.models.property import PropertyUnit, Project

class PropertyMatchingService:
    """
    Weighted Real-Estate Recommendation Engine
    - Location Proximity (30% weight)
    - Budget Match (25% weight)
    - Bedrooms/Configuration (15% weight)
    - Carpet/Super Area (10% weight)
    - Facing/Vastu (10% weight)
    - Amenities & Preferences (10% weight)
    """

    @staticmethod
    def match_units_for_requirement(db: Session, req: CustomerRequirement, limit: int = 10) -> List[Dict[str, Any]]:
        # Fetch available or held units
        units = db.query(PropertyUnit).join(Project).filter(
            PropertyUnit.tenant_id == req.tenant_id,
            PropertyUnit.status.in_(["AVAILABLE", "HELD"])
        ).all()

        ranked_results = []
        for unit in units:
            project = unit.project
            score_data = PropertyMatchingService.compute_unit_match_score(req, unit, project)
            if score_data["total_score"] >= 40.0:  # Minimum 40% match threshold
                ranked_results.append({
                    "unit": unit,
                    "project": project,
                    "match_score": score_data["total_score"],
                    "breakdown": score_data["breakdown"],
                    "is_perfect_budget": score_data["is_perfect_budget"],
                    "is_perfect_location": score_data["is_perfect_location"]
                })

        # Sort descending by match score
        ranked_results.sort(key=lambda x: x["match_score"], reverse=True)
        return ranked_results[:limit]

    @staticmethod
    def compute_unit_match_score(req: CustomerRequirement, unit: PropertyUnit, project: Project) -> Dict[str, Any]:
        breakdown = {}
        total_score = 0.0

        # 1. Location Match (30 points)
        location_score = 0.0
        preferred_locs = [l.lower() for l in (req.preferred_locations or [])]
        proj_loc = (project.location_area or "").lower()
        proj_city = (project.city or "").lower()

        if any(pl in proj_loc or pl in proj_city for pl in preferred_locs):
            location_score = 30.0
            breakdown["Location Match"] = "100% (Exact Area match)"
        elif preferred_locs and any(proj_city in pl for pl in preferred_locs):
            location_score = 20.0
            breakdown["Location Match"] = "66% (Same City)"
        else:
            location_score = 12.0
            breakdown["Location Match"] = "40% (Alternative Sub-market)"
        total_score += location_score

        # 2. Budget Match (25 points)
        budget_score = 0.0
        unit_price = unit.total_estimated_price or unit.base_price
        is_perfect_budget = False
        if req.budget_max > 0:
            if req.budget_min <= unit_price <= req.budget_max:
                budget_score = 25.0
                is_perfect_budget = True
                breakdown["Budget Match"] = "100% (Within specified budget)"
            elif unit_price <= req.budget_max * 1.15:  # Within 15% stretch
                budget_score = 18.0
                breakdown["Budget Match"] = "72% (Within 15% stretch budget)"
            elif unit_price <= req.budget_max * 1.30:  # Within 30%
                budget_score = 10.0
                breakdown["Budget Match"] = "40% (Stretch budget option)"
            else:
                budget_score = 2.0
                breakdown["Budget Match"] = "10% (Exceeds budget target)"
        else:
            budget_score = 15.0
            breakdown["Budget Match"] = "Budget not capped"
        total_score += budget_score

        # 3. Bedrooms / Configuration (15 points)
        bedroom_score = 0.0
        if req.min_bedrooms <= unit.bedrooms <= req.max_bedrooms:
            bedroom_score = 15.0
            breakdown["Configuration (BHK)"] = f"100% (Matches {unit.bedrooms} BHK requirement)"
        elif unit.bedrooms == req.min_bedrooms - 1 or unit.bedrooms == req.max_bedrooms + 1:
            bedroom_score = 8.0
            breakdown["Configuration (BHK)"] = f"53% (Nearby config: {unit.bedrooms} BHK)"
        else:
            bedroom_score = 2.0
            breakdown["Configuration (BHK)"] = f"13% ({unit.bedrooms} BHK)"
        total_score += bedroom_score

        # 4. Carpet Area / Super Built-up Area (10 points)
        area_score = 0.0
        unit_area = unit.carpet_area_sqft or 1000.0
        if req.min_carpet_area_sqft <= unit_area <= (req.max_carpet_area_sqft or 5000.0):
            area_score = 10.0
            breakdown["Carpet Area"] = f"100% ({unit_area} sq.ft within requirement)"
        elif unit_area >= req.min_carpet_area_sqft * 0.85:
            area_score = 7.0
            breakdown["Carpet Area"] = f"70% ({unit_area} sq.ft near threshold)"
        else:
            area_score = 3.0
            breakdown["Carpet Area"] = f"30% ({unit_area} sq.ft)"
        total_score += area_score

        # 5. Facing / Vastu Preference (10 points)
        facing_score = 0.0
        req_facings = [f.upper() for f in (req.preferred_facing or [])]
        if req_facings:
            if unit.facing and unit.facing.upper() in req_facings:
                facing_score = 10.0
                breakdown["Facing & Vastu"] = f"100% ({unit.facing} facing match)"
            else:
                facing_score = 4.0
                breakdown["Facing & Vastu"] = f"40% ({unit.facing} facing)"
        else:
            facing_score = 8.0
            breakdown["Facing & Vastu"] = "No strict facing preference"
        total_score += facing_score

        # 6. Amenities & Developer Reputation (10 points)
        amenity_score = 0.0
        req_amenities = req.amenity_preferences or []
        proj_amenities = project.amenities or []
        if req_amenities and proj_amenities:
            matched_count = sum(1 for a in req_amenities if a in proj_amenities)
            ratio = matched_count / max(1, len(req_amenities))
            amenity_score = round(ratio * 10.0, 1)
            breakdown["Amenities"] = f"{int(ratio*100)}% ({matched_count}/{len(req_amenities)} matched)"
        else:
            amenity_score = 8.0
            breakdown["Amenities"] = "Standard amenity package included"
        total_score += amenity_score

        total_score = round(min(100.0, max(0.0, total_score)), 1)
        return {
            "total_score": total_score,
            "breakdown": breakdown,
            "is_perfect_budget": is_perfect_budget,
            "is_perfect_location": location_score >= 30.0
        }
