from typing import Dict, Any, List
from sqlalchemy.orm import Session
from sqlalchemy import func
from backend.app.models.lead import Lead
from backend.app.models.customer import Customer
from backend.app.models.property import PropertyUnit, Project
from backend.app.models.site_visit import SiteVisit
from backend.app.models.pipeline import Opportunity
from backend.app.models.finance import Booking, PaymentTransaction
from backend.app.models.partner import BrokerPartner, CommissionRecord

class AnalyticsService:
    """Aggregates multi-dimensional executive, sales, inventory, and financial KPIs."""
    @staticmethod
    def get_executive_kpis(db: Session, tenant_id: str) -> Dict[str, Any]:
        # Lead metrics
        total_leads = db.query(func.count(Lead.id)).filter(Lead.tenant_id == tenant_id, Lead.is_duplicate == False).scalar() or 0
        hot_leads = db.query(func.count(Lead.id)).filter(Lead.tenant_id == tenant_id, Lead.category.in_(["HOT", "VERY_HOT"])).scalar() or 0
        
        # Site visits
        total_visits = db.query(func.count(SiteVisit.id)).filter(SiteVisit.tenant_id == tenant_id).scalar() or 0
        completed_visits = db.query(func.count(SiteVisit.id)).filter(SiteVisit.tenant_id == tenant_id, SiteVisit.status == "COMPLETED").scalar() or 0
        
        # Pipeline
        active_deals = db.query(func.count(Opportunity.id)).filter(Opportunity.tenant_id == tenant_id, Opportunity.stage.notin_(["CLOSED_WON", "CLOSED_LOST"])).scalar() or 0
        pipeline_value = db.query(func.sum(Opportunity.expected_deal_value)).filter(Opportunity.tenant_id == tenant_id, Opportunity.stage.notin_(["CLOSED_WON", "CLOSED_LOST"])).scalar() or 0.0
        
        # Bookings & Revenue
        total_bookings = db.query(func.count(Booking.id)).filter(Booking.tenant_id == tenant_id, Booking.status.in_(["CONFIRMED", "AGREEMENT_SIGNED", "ALLOTTED"])).scalar() or 0
        total_sales_revenue = db.query(func.sum(Booking.grand_total_price)).filter(Booking.tenant_id == tenant_id, Booking.status.in_(["CONFIRMED", "AGREEMENT_SIGNED", "ALLOTTED"])).scalar() or 0.0
        total_collected = db.query(func.sum(PaymentTransaction.amount)).filter(PaymentTransaction.tenant_id == tenant_id, PaymentTransaction.status == "VERIFIED").scalar() or 0.0
        total_outstanding = max(0.0, total_sales_revenue - total_collected)
        
        # Inventory
        total_units = db.query(func.count(PropertyUnit.id)).filter(PropertyUnit.tenant_id == tenant_id).scalar() or 0
        available_units = db.query(func.count(PropertyUnit.id)).filter(PropertyUnit.tenant_id == tenant_id, PropertyUnit.status == "AVAILABLE").scalar() or 0
        held_units = db.query(func.count(PropertyUnit.id)).filter(PropertyUnit.tenant_id == tenant_id, PropertyUnit.status == "HELD").scalar() or 0
        sold_units = db.query(func.count(PropertyUnit.id)).filter(PropertyUnit.tenant_id == tenant_id, PropertyUnit.status.in_(["BOOKED", "SOLD"])).scalar() or 0

        # Channel Partners
        total_brokers = db.query(func.count(BrokerPartner.id)).filter(BrokerPartner.tenant_id == tenant_id).scalar() or 0
        total_commissions = db.query(func.sum(CommissionRecord.total_commission_amount)).filter(CommissionRecord.tenant_id == tenant_id).scalar() or 0.0

        # Conversion rate
        conversion_rate = round((total_bookings / max(1, total_leads)) * 100.0, 1)

        return {
            "leads": {
                "total": total_leads,
                "hot": hot_leads,
                "conversion_rate_percentage": conversion_rate
            },
            "site_visits": {
                "total": total_visits,
                "completed": completed_visits
            },
            "pipeline": {
                "active_deals": active_deals,
                "pipeline_value": pipeline_value
            },
            "revenue": {
                "total_sales_value": total_sales_revenue,
                "total_collected": total_collected,
                "total_outstanding": total_outstanding,
                "total_bookings": total_bookings
            },
            "inventory": {
                "total_units": total_units,
                "available": available_units,
                "held": held_units,
                "sold_or_booked": sold_units,
                "occupancy_rate_percentage": round((sold_units / max(1, total_units)) * 100.0, 1)
            },
            "partners": {
                "active_brokers": total_brokers,
                "commissions_accrued": total_commissions
            }
        }
