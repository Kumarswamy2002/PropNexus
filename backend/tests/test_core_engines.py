import pytest
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker
from backend.app.core.database import Base
from backend.app.models.organization import Organization, User
from backend.app.models.property import Developer, Project, Tower, PropertyUnit
from backend.app.models.lead import Lead
from backend.app.models.customer import Customer, CustomerRequirement
from backend.app.models.finance import Booking
from backend.app.models.partner import BrokerPartner
from backend.app.services.lead_service import LeadScoringService, LeadDeduplicationService
from backend.app.services.matching_service import PropertyMatchingService
from backend.app.services.pricing_service import PricingEngineService
from backend.app.services.finance_service import FinanceMilestoneService
from backend.app.services.commission_service import CommissionCalculationService
from backend.app.services.inventory_service import InventoryService
from backend.app.core.hold_manager import InventoryHoldManager

# In-memory test DB
TEST_DATABASE_URL = "sqlite:///:memory:"
test_engine = create_engine(TEST_DATABASE_URL, connect_args={"check_same_thread": False})
TestingSessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=test_engine)

@pytest.fixture
def db():
    Base.metadata.create_all(bind=test_engine)
    session = TestingSessionLocal()
    yield session
    session.close()
    Base.metadata.drop_all(bind=test_engine)

def test_lead_scoring_algorithm():
    # Test High Ticket Hot Lead
    hot_lead = Lead(
        lead_number="PN-TEST-1",
        first_name="High",
        last_name="Intent",
        phone="+91 99999 11111",
        preferred_location="Whitefield",
        property_type="APARTMENT",
        budget_max=16000000.0, # 1.6 Cr
        source="WEBSITE",
        status="NEW"
    )
    score, category, breakdown = LeadScoringService.calculate_score(hot_lead)
    assert score >= 65
    assert category in ["HOT", "VERY_HOT"]
    assert "Budget Qualification (High Ticket)" in breakdown

def test_property_cost_sheet_math():
    project = Project(
        name="Test Skyview",
        code="SKY",
        city="Bangalore",
        location_area="Whitefield",
        base_price_sqft=7000.0,
        floor_rise_charge_per_floor=50.0,
        car_parking_charge=400000.0,
        clubhouse_charge=200000.0,
        gst_percentage=5.0
    )
    unit = PropertyUnit(
        unit_number="A-501",
        floor_number=5,
        super_builtup_area_sqft=1500.0,
        carpet_area_sqft=1150.0,
        base_rate_sqft=7000.0,
        plc_rate_sqft=200.0,
        is_corner_unit=True,
        is_park_facing=True
    )
    cost = PricingEngineService.calculate_cost_sheet(unit, project, discount_amount=100000.0)
    
    expected_base = 1500.0 * 7000.0 # 1,05,00,000
    expected_plc = 1500.0 * 200.0   # 3,00,000
    expected_floor_rise = 5 * 50.0 * 1500.0 # 3,75,000
    
    assert cost["base_amount"] == expected_base
    assert cost["plc_amount"] == expected_plc
    assert cost["floor_rise_amount"] == expected_floor_rise
    assert cost["gst_amount"] > 0
    assert cost["grand_total"] > cost["agreement_cost"]

def test_inventory_concurrency_hold_manager():
    mgr = InventoryHoldManager(default_ttl_seconds=10)
    
    # User 1 holds unit
    success1, msg1, data1 = mgr.acquire_hold("unit-101", "usr-1", "cust-1", "org-1")
    assert success1 is True
    
    # User 2 tries to hold same unit concurrently -> should conflict
    success2, msg2, data2 = mgr.acquire_hold("unit-101", "usr-2", "cust-2", "org-1")
    assert success2 is False
    assert "currently held" in msg2

    # User 1 releases hold
    rel_success, rel_msg = mgr.release_hold("unit-101", "usr-1")
    assert rel_success is True

    # User 2 now can acquire hold
    success3, msg3, data3 = mgr.acquire_hold("unit-101", "usr-2", "cust-2", "org-1")
    assert success3 is True

def test_broker_commission_tiers(db):
    org = Organization(id="org-t1", code="T1", name="Test Org")
    db.add(org)
    
    broker_gold = BrokerPartner(
        id="brk-g1",
        tenant_id="org-t1",
        partner_code="BRK-GOLD",
        company_name="Gold Broker",
        contact_person="Agent G",
        email="gold@broker.com",
        phone="9998887776",
        tier="GOLD", # 2.5%
        commission_percentage=2.5
    )
    db.add(broker_gold)

    booking = Booking(
        id="bk-t1",
        tenant_id="org-t1",
        booking_number="BK-T1",
        customer_id="cust-1",
        project_id="prj-1",
        unit_id="unit-1",
        assigned_agent_id="agt-1",
        grand_total_price=10000000.0 # 1 Crore
    )
    db.add(booking)
    db.commit()

    rec = CommissionCalculationService.calculate_and_create_broker_commission(db, booking, broker_gold)
    assert rec.deal_value == 10000000.0
    assert rec.commission_rate_percentage == 2.5
    assert rec.total_commission_amount == 250000.0 # 2.5 Lakhs
    assert rec.tds_amount == 12500.0 # 5% TDS
    assert rec.net_payable_amount == 237500.0
