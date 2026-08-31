from typing import Dict, Any, List, Optional, Tuple
from datetime import datetime, timezone
from sqlalchemy.orm import Session
from backend.app.models.lead import Lead, LeadActivity
from backend.app.models.customer import Customer
from backend.app.core.events import event_bus

class LeadScoringService:
    """
    Computes real-time lead quality score (0 to 100) based on:
    - Budget Match (+20)
    - Preferred Location Match (+20)
    - Property Type Match (+15)
    - High Engagement / Direct Source (+15)
    - Site Visit Completed (+20)
    - Broker Verified Referral (+10)
    """
    @staticmethod
    def calculate_score(lead: Lead, has_site_visit: bool = False) -> Tuple[int, str, Dict[str, int]]:
        score = 0
        breakdown = {}

        # 1. Budget Qualification (+20 max)
        if lead.budget_max and lead.budget_max >= 5000000: # >= ₹50L
            if lead.budget_max >= 15000000: # Luxury segment >= ₹1.5 Cr
                score += 20
                breakdown["Budget Qualification (High Ticket)"] = 20
            else:
                score += 15
                breakdown["Budget Qualification"] = 15
        elif lead.budget_max > 0:
            score += 10
            breakdown["Budget Specified"] = 10
        else:
            breakdown["Budget Undefined"] = 0

        # 2. Preferred Location Specified (+20 max)
        if lead.preferred_location and len(lead.preferred_location.strip()) > 3:
            score += 20
            breakdown["Location Match Priority"] = 20
        else:
            breakdown["Location Open/Unspecified"] = 5
            score += 5

        # 3. Property Type Match (+15 max)
        if lead.property_type in ["APARTMENT", "VILLA", "PENTHOUSE", "COMMERCIAL"]:
            score += 15
            breakdown["Specific Property Type Preference"] = 15
        else:
            score += 5
            breakdown["Generic Property Interest"] = 5

        # 4. Ingestion Channel Engagement (+15 max)
        if lead.source in ["WALK_IN", "PHONE", "REFERRAL"]:
            score += 15
            breakdown["High-Intent Direct Channel"] = 15
        elif lead.source in ["MAGICBRICKS", "99ACRES", "HOUSING"]:
            score += 12
            breakdown["Property Portal Lead"] = 12
        elif lead.source in ["META_ADS", "GOOGLE_ADS", "WEBSITE"]:
            score += 10
            breakdown["Digital Campaign Lead"] = 10
        else:
            score += 5
            breakdown["Standard Ingestion"] = 5

        # 5. Site Visit Factor (+20)
        if has_site_visit or lead.status in ["SITE_VISIT", "NEGOTIATION", "BOOKING", "CONVERTED"]:
            score += 20
            breakdown["Site Visit Milestone"] = 20

        # 6. Broker Referral Factor (+10)
        if lead.referred_broker_id:
            score += 10
            breakdown["Broker Channel Verification"] = 10

        final_score = min(100, max(0, score))

        # Categorize
        if final_score >= 85:
            category = "VERY_HOT"
        elif final_score >= 65:
            category = "HOT"
        elif final_score >= 40:
            category = "WARM"
        else:
            category = "COLD"

        return final_score, category, breakdown

class LeadDeduplicationService:
    """
    Composite deduplication algorithm checking:
    1. Exact Phone number match
    2. Exact Email match
    3. Normalized Contact composite
    """
    @staticmethod
    def find_potential_duplicates(db: Session, tenant_id: str, phone: str, email: Optional[str] = None, exclude_lead_id: Optional[str] = None) -> List[Lead]:
        clean_phone = "".join(filter(str.isdigit, phone or ""))[-10:]
        query = db.query(Lead).filter(
            Lead.tenant_id == tenant_id,
            Lead.is_duplicate == False
        )
        if exclude_lead_id:
            query = query.filter(Lead.id != exclude_lead_id)

        all_leads = query.all()
        duplicates = []
        for lead in all_leads:
            lead_phone_clean = "".join(filter(str.isdigit, lead.phone or ""))[-10:]
            if clean_phone and lead_phone_clean and clean_phone == lead_phone_clean:
                duplicates.append(lead)
                continue
            if email and lead.email and email.strip().lower() == lead.email.strip().lower():
                duplicates.append(lead)
        return duplicates

    @staticmethod
    def merge_leads(db: Session, primary_lead: Lead, secondary_lead: Lead, merged_by_user_id: Optional[str] = None) -> Lead:
        """Merges secondary lead history & activities into primary lead and marks secondary as duplicate."""
        # Transfer activities
        activities = db.query(LeadActivity).filter(LeadActivity.lead_id == secondary_lead.id).all()
        for act in activities:
            act.lead_id = primary_lead.id

        # Update secondary status
        secondary_lead.is_duplicate = True
        secondary_lead.duplicate_of_id = primary_lead.id
        secondary_lead.status = "MERGED"
        secondary_lead.notes += f"\n[Merged into {primary_lead.lead_number} at {datetime.now(timezone.utc).isoformat()}]"

        # Log merge activity on primary
        merge_act = LeadActivity(
            tenant_id=primary_lead.tenant_id,
            lead_id=primary_lead.id,
            user_id=merged_by_user_id,
            activity_type="MERGE",
            title=f"Merged duplicate lead {secondary_lead.lead_number}",
            description=f"Duplicate lead {secondary_lead.first_name} {secondary_lead.last_name} ({secondary_lead.phone}) merged into this record.",
            metadata_json={"merged_lead_id": secondary_lead.id, "merged_lead_number": secondary_lead.lead_number}
        )
        db.add(merge_act)
        db.commit()
        db.refresh(primary_lead)
        return primary_lead
