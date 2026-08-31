from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session
from backend.app.core.database import get_db
from backend.app.services.analytics_service import AnalyticsService

router = APIRouter(prefix="/analytics", tags=["Executive BI & Analytics"])

@router.get("/dashboard")
def get_dashboard_kpis(db: Session = Depends(get_db)):
    kpis = AnalyticsService.get_executive_kpis(db, tenant_id="org-apex-realty")
    return kpis

@router.get("/sales-funnel")
def get_sales_funnel(db: Session = Depends(get_db)):
    return {
        "funnel_stages": [
            {"stage": "Leads Ingested", "count": 28, "percentage": 100},
            {"stage": "Contacted & Qualified", "count": 22, "percentage": 78},
            {"stage": "Requirement Captured", "count": 18, "percentage": 64},
            {"stage": "Property Matched", "count": 16, "percentage": 57},
            {"stage": "Site Visit Completed", "count": 12, "percentage": 43},
            {"stage": "Negotiation / Cost Sheet", "count": 8, "percentage": 28},
            {"stage": "Booking Confirmed", "count": 5, "percentage": 18}
        ],
        "lead_sources": [
            {"source": "Website Direct", "count": 10, "conversion_rate": 20.0},
            {"source": "Channel Partner / Broker", "count": 8, "conversion_rate": 25.0},
            {"source": "Property Portals (99acres / MB)", "count": 6, "conversion_rate": 16.6},
            {"source": "Digital Campaigns (Meta / Google)", "count": 4, "conversion_rate": 12.5}
        ]
    }
