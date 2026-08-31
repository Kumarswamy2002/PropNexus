from datetime import datetime, timezone, timedelta
from sqlalchemy.orm import Session
from backend.app.core.security import get_password_hash
from backend.app.models.organization import Organization, Team, User
from backend.app.models.property import Developer, Project, Tower, PropertyUnit
from backend.app.models.lead import Lead, LeadActivity
from backend.app.models.customer import Customer, CustomerRequirement, CustomerTimelineActivity
from backend.app.models.matching import PropertyMatch, SavedProperty
from backend.app.models.site_visit import SiteVisit
from backend.app.models.pipeline import Opportunity, FollowUp, TaskItem
from backend.app.models.finance import Booking, PaymentMilestone, PaymentTransaction
from backend.app.models.partner import BrokerPartner, CommissionRecord
from backend.app.models.audit import DocumentVault, WorkflowRule, NotificationRecord, ImmutableAuditLog
from backend.app.services.lead_service import LeadScoringService
from backend.app.services.pricing_service import PricingEngineService

def seed_database(db: Session):
    # Check if already seeded
    existing_org = db.query(Organization).first()
    if existing_org:
        print("Database already contains records. Skipping initial seeding.")
        return

    print("Seeding PropNexus Enterprise Database with realistic multi-tenant data...")
    now = datetime.now(timezone.utc)

    # 1. Organization
    org = Organization(
        id="org-apex-realty",
        code="APEX",
        name="Apex Realty Holdings & Developers Ltd.",
        domain="apexrealty.com",
        currency="INR",
        timezone="Asia/Kolkata",
        settings_json={
            "rera_state": "Karnataka RERA",
            "support_email": "concierge@apexrealty.com",
            "support_phone": "+91 80 4567 8900",
            "brand_accent_color": "#10B981"
        }
    )
    db.add(org)

    # 2. Teams
    team_residential = Team(
        id="team-res-bangalore",
        tenant_id=org.id,
        name="Bangalore Residential Sales Alpha",
        description="Core residential project specialists for East & North Bangalore corridors.",
        target_amount=50000000.0 # 5 Crores target
    )
    team_luxury = Team(
        id="team-lux-villas",
        tenant_id=org.id,
        name="Luxury & Penthouse Portfolio Team",
        description="High net-worth clientele specialists.",
        target_amount=100000000.0 # 10 Crores target
    )
    db.add_all([team_residential, team_luxury])

    # 3. Users with all 6 Pre-built Roles
    default_password_hash = get_password_hash("PropNexus@2026")

    user_super_admin = User(
        id="usr-super-admin",
        tenant_id=org.id,
        email="admin@propnexus.internal",
        full_name="Alexander Wright (Super Admin)",
        phone="+91 98000 00001",
        hashed_password=default_password_hash,
        role="SUPER_ADMIN"
    )
    user_org_admin = User(
        id="usr-org-admin",
        tenant_id=org.id,
        team_id=team_residential.id,
        email="vikram.malhotra@apexrealty.com",
        full_name="Vikram Malhotra (Managing Director / Org Admin)",
        phone="+91 98111 22334",
        hashed_password=default_password_hash,
        role="ORG_ADMIN"
    )
    user_manager = User(
        id="usr-sales-manager",
        tenant_id=org.id,
        team_id=team_residential.id,
        email="priya.sharma@apexrealty.com",
        full_name="Priya Sharma (VP of Sales)",
        phone="+91 98222 33445",
        hashed_password=default_password_hash,
        role="SALES_MANAGER"
    )
    user_agent_1 = User(
        id="usr-agent-rahul",
        tenant_id=org.id,
        team_id=team_residential.id,
        email="rahul.verma@apexrealty.com",
        full_name="Rahul Verma (Senior Sales Specialist)",
        phone="+91 98333 44556",
        hashed_password=default_password_hash,
        role="SALES_AGENT"
    )
    user_agent_2 = User(
        id="usr-agent-sneha",
        tenant_id=org.id,
        team_id=team_luxury.id,
        email="sneha.rao@apexrealty.com",
        full_name="Sneha Rao (Luxury Property Consultant)",
        phone="+91 98444 55667",
        hashed_password=default_password_hash,
        role="SALES_AGENT"
    )
    user_broker = User(
        id="usr-broker-ramesh",
        tenant_id=org.id,
        email="ramesh.gupta@shrikrishnaproperties.in",
        full_name="Ramesh Gupta (Channel Partner - Shri Krishna Realty)",
        phone="+91 98555 66778",
        hashed_password=default_password_hash,
        role="BROKER"
    )
    user_customer = User(
        id="usr-cust-rajesh",
        tenant_id=org.id,
        email="rajesh.kumar.tech@gmail.com",
        full_name="Rajesh Kumar (Verified Buyer)",
        phone="+91 98666 77889",
        hashed_password=default_password_hash,
        role="CUSTOMER"
    )
    db.add_all([
        user_super_admin, user_org_admin, user_manager,
        user_agent_1, user_agent_2, user_broker, user_customer
    ])

    # 4. Developers & Projects (5-tier hierarchy)
    dev_apex = Developer(
        id="dev-apex-group",
        tenant_id=org.id,
        name="Apex Infrastructure & Luxury Developers",
        registration_number="PRM/KA/RERA/1251/446/DEV001928",
        contact_person="Vikram Malhotra",
        phone="+91 80 4567 8900",
        email="projects@apexrealty.com",
        description="Pioneering sustainable ultra-luxury residential towers with green rating standards."
    )
    db.add(dev_apex)

    # Project 1: Apex Skyview Residences (Whitefield, Bangalore)
    proj_skyview = Project(
        id="prj-skyview",
        tenant_id=org.id,
        developer_id=dev_apex.id,
        name="Apex Skyview Residences",
        code="SKYVIEW",
        rera_number="PRM/KA/RERA/1251/446/PR/220301/004782",
        project_type="LUXURY_APARTMENTS",
        status="UNDER_CONSTRUCTION",
        city="Bangalore",
        location_area="Whitefield - ITPL Main Road",
        address="Survey No. 42/1, Pattandur Agrahara, Whitefield, Bangalore 560066",
        latitude=12.9856,
        longitude=77.7348,
        total_area_acres=6.5,
        total_towers=3,
        total_units=18,
        available_units=12,
        base_price_sqft=7200.0,
        floor_rise_charge_per_floor=60.0,
        car_parking_charge=400000.0,
        clubhouse_charge=250000.0,
        gst_percentage=5.0,
        launch_date=now - timedelta(days=180),
        possession_date=now + timedelta(days=540),
        amenities=["Grand Clubhouse (35,000 sq.ft)", "Temperature Controlled Infinity Pool", "Sky Lounge on 24th Floor", "Squash & Tennis Courts", "EV Charging Bays", "Multi-tier 24/7 Smart Security"],
        description="Iconic 28-storey twin towers offering panoramic views, 80% open green landscapes, and seamless metro connectivity."
    )

    # Project 2: Apex Grand Palms (Sarjapur Road, Bangalore)
    proj_palms = Project(
        id="prj-grand-palms",
        tenant_id=org.id,
        developer_id=dev_apex.id,
        name="Apex Grand Palms & Villas",
        code="GRNPALMS",
        rera_number="PRM/KA/RERA/1251/446/PR/230115/005612",
        project_type="VILLAS",
        status="READY_TO_MOVE",
        city="Bangalore",
        location_area="Sarjapur Road, Hadosiddapura",
        address="Plot 108, Sarjapur Main Road, Carmelaram Post, Bangalore 560035",
        latitude=12.8984,
        longitude=77.6974,
        total_area_acres=12.0,
        total_towers=2,
        total_units=12,
        available_units=7,
        base_price_sqft=9500.0,
        floor_rise_charge_per_floor=0.0,
        car_parking_charge=500000.0,
        clubhouse_charge=300000.0,
        gst_percentage=5.0,
        launch_date=now - timedelta(days=365),
        possession_date=now + timedelta(days=60),
        amenities=["Private Heated Pool", "Private Garden Gazebo", "Double Height Living Area", "Solar Microgrid Backup", "Concierge Butler Service"],
        description="Signature 4 & 5 BHK luxury villas designed with Mediterranean architecture and private courtyards."
    )
    db.add_all([proj_skyview, proj_palms])

    # Towers
    tower_a = Tower(
        id="twr-skyview-a",
        tenant_id=org.id,
        project_id=proj_skyview.id,
        name="Tower A (Orion)",
        code="TWA",
        total_floors=15,
        units_per_floor=4,
        construction_stage="SLAB_10"
    )
    tower_b = Tower(
        id="twr-skyview-b",
        tenant_id=org.id,
        project_id=proj_skyview.id,
        name="Tower B (Pegasus)",
        code="TWB",
        total_floors=15,
        units_per_floor=4,
        construction_stage="SUPERSTRUCTURE"
    )
    tower_villa = Tower(
        id="twr-palms-villas",
        tenant_id=org.id,
        project_id=proj_palms.id,
        name="Villa Boulevard East",
        code="VBE",
        total_floors=2,
        units_per_floor=2,
        construction_stage="OC_RECEIVED"
    )
    db.add_all([tower_a, tower_b, tower_villa])

    # 5. Property Units across Floors
    unit_specs = [
        # Tower A Units
        {"id": "unit-a-201", "tower": tower_a, "project": proj_skyview, "num": "A-201", "floor": 2, "type": "2BHK", "bed": 2, "bath": 2, "balc": 2, "facing": "EAST", "sba": 1280.0, "ca": 960.0, "plc": 150.0, "status": "AVAILABLE", "corner": False, "park": True},
        {"id": "unit-a-202", "tower": tower_a, "project": proj_skyview, "num": "A-202", "floor": 2, "type": "3BHK", "bed": 3, "bath": 3, "balc": 2, "facing": "NORTH_EAST", "sba": 1720.0, "ca": 1310.0, "plc": 250.0, "status": "AVAILABLE", "corner": True, "park": True},
        {"id": "unit-a-501", "tower": tower_a, "project": proj_skyview, "num": "A-501", "floor": 5, "type": "2BHK", "bed": 2, "bath": 2, "balc": 2, "facing": "EAST", "sba": 1280.0, "ca": 960.0, "plc": 150.0, "status": "AVAILABLE", "corner": False, "park": True},
        {"id": "unit-a-502", "tower": tower_a, "project": proj_skyview, "num": "A-502", "floor": 5, "type": "3BHK", "bed": 3, "bath": 3, "balc": 3, "facing": "NORTH", "sba": 1750.0, "ca": 1335.0, "plc": 250.0, "status": "HELD", "corner": True, "park": True},
        {"id": "unit-a-1001", "tower": tower_a, "project": proj_skyview, "num": "A-1001", "floor": 10, "type": "3BHK", "bed": 3, "bath": 3, "balc": 3, "facing": "EAST", "sba": 1750.0, "ca": 1335.0, "plc": 250.0, "status": "BOOKED", "corner": True, "park": True},
        {"id": "unit-a-1002", "tower": tower_a, "project": proj_skyview, "num": "A-1002", "floor": 10, "type": "3BHK", "bed": 3, "bath": 3, "balc": 3, "facing": "NORTH_EAST", "sba": 1820.0, "ca": 1390.0, "plc": 300.0, "status": "AVAILABLE", "corner": True, "park": True},
        {"id": "unit-a-1401", "tower": tower_a, "project": proj_skyview, "num": "A-1401", "floor": 14, "type": "4BHK", "bed": 4, "bath": 4, "balc": 4, "facing": "NORTH_EAST", "sba": 2650.0, "ca": 2040.0, "plc": 400.0, "status": "AVAILABLE", "corner": True, "park": True},
        {"id": "unit-a-1501", "tower": tower_a, "project": proj_skyview, "num": "A-1501 (Penthouse)", "floor": 15, "type": "PENTHOUSE", "bed": 4, "bath": 5, "balc": 4, "facing": "EAST", "sba": 3400.0, "ca": 2720.0, "plc": 500.0, "status": "AVAILABLE", "corner": True, "park": True},

        # Tower B Units
        {"id": "unit-b-301", "tower": tower_b, "project": proj_skyview, "num": "B-301", "floor": 3, "type": "2BHK", "bed": 2, "bath": 2, "balc": 2, "facing": "WEST", "sba": 1250.0, "ca": 940.0, "plc": 100.0, "status": "AVAILABLE", "corner": False, "park": False},
        {"id": "unit-b-302", "tower": tower_b, "project": proj_skyview, "num": "B-302", "floor": 3, "type": "3BHK", "bed": 3, "bath": 3, "balc": 2, "facing": "NORTH", "sba": 1690.0, "ca": 1285.0, "plc": 200.0, "status": "AVAILABLE", "corner": True, "park": True},
        {"id": "unit-b-701", "tower": tower_b, "project": proj_skyview, "num": "B-701", "floor": 7, "type": "3BHK", "bed": 3, "bath": 3, "balc": 3, "facing": "EAST", "sba": 1720.0, "ca": 1310.0, "plc": 250.0, "status": "AVAILABLE", "corner": False, "park": True},
        {"id": "unit-b-702", "tower": tower_b, "project": proj_skyview, "num": "B-702", "floor": 7, "type": "3BHK", "bed": 3, "bath": 3, "balc": 3, "facing": "EAST", "sba": 1720.0, "ca": 1310.0, "plc": 250.0, "status": "SOLD", "corner": True, "park": True},

        # Grand Palms Villas
        {"id": "unit-v-101", "tower": tower_villa, "project": proj_palms, "num": "Villa 101 (Imperial)", "floor": 1, "type": "VILLA", "bed": 4, "bath": 5, "balc": 3, "facing": "EAST", "sba": 3850.0, "ca": 3150.0, "plc": 500.0, "status": "AVAILABLE", "corner": True, "park": True},
        {"id": "unit-v-102", "tower": tower_villa, "project": proj_palms, "num": "Villa 102 (Royal)", "floor": 1, "type": "VILLA", "bed": 5, "bath": 6, "balc": 4, "facing": "NORTH_EAST", "sba": 4600.0, "ca": 3800.0, "plc": 600.0, "status": "AVAILABLE", "corner": True, "park": True},
    ]

    for item in unit_specs:
        base_rate = item["project"].base_price_sqft
        base_amt = round(item["sba"] * base_rate, 2)
        plc_amt = round(item["sba"] * item["plc"], 2)
        floor_rise = round(item["floor"] * (item["project"].floor_rise_charge_per_floor or 0.0) * item["sba"], 2)
        total_est = round(base_amt + plc_amt + floor_rise + (item["project"].car_parking_charge or 0) + (item["project"].clubhouse_charge or 0), 2)
        total_with_tax = round(total_est * 1.05, 2)

        pu = PropertyUnit(
            id=item["id"],
            tenant_id=org.id,
            project_id=item["project"].id,
            tower_id=item["tower"].id,
            unit_number=item["num"],
            floor_number=item["floor"],
            unit_type=item["type"],
            bedrooms=item["bed"],
            bathrooms=item["bath"],
            balconies=item["balc"],
            facing=item["facing"],
            super_builtup_area_sqft=item["sba"],
            carpet_area_sqft=item["ca"],
            base_rate_sqft=base_rate,
            plc_rate_sqft=item["plc"],
            floor_rise_total=floor_rise,
            base_price=base_amt,
            total_estimated_price=total_with_tax,
            status=item["status"],
            is_corner_unit=item["corner"],
            is_park_facing=item["park"],
            held_by_user_id=user_agent_1.id if item["status"] == "HELD" else None,
            held_for_customer_id=user_customer.id if item["status"] == "HELD" else None,
            hold_expires_at=now + timedelta(minutes=25) if item["status"] == "HELD" else None,
            amenities=["Vastu Compliant", "Italian Marble Finish", "Large Deck Balcony", "Piped Gas Connection"]
        )
        db.add(pu)

    # 6. Channel Partner (Broker)
    broker_partner = BrokerPartner(
        id="brk-shri-krishna",
        tenant_id=org.id,
        user_id=user_broker.id,
        partner_code="BRK-8812",
        company_name="Shri Krishna Realty & Associates",
        contact_person="Ramesh Gupta",
        email="ramesh.gupta@shrikrishnaproperties.in",
        phone="+91 98555 66778",
        rera_broker_id="PRM/KA/RERA/1251/446/AG/180512/000987",
        tier="GOLD", # 2.5% commission tier
        commission_percentage=2.5,
        total_leads_submitted=14,
        total_bookings_closed=3,
        total_commission_earned=845000.0,
        total_commission_paid=600000.0,
        status="ACTIVE"
    )
    db.add(broker_partner)

    # 7. Leads (with scoring & duplicate clusters)
    lead_1 = Lead(
        id="lead-101",
        tenant_id=org.id,
        lead_number="PN-10234",
        first_name="Rajesh",
        last_name="Kumar",
        email="rajesh.kumar.tech@gmail.com",
        phone="+91 98666 77889",
        city="Bangalore",
        source="WEBSITE",
        campaign="Google Search - Luxury 3BHK Whitefield",
        property_interest="Apex Skyview - 3 BHK Premium",
        property_type="APARTMENT",
        budget_min=12000000.0, # 1.2 Cr
        budget_max=16000000.0, # 1.6 Cr
        preferred_location="Whitefield, Bangalore",
        status="NEGOTIATION",
        stage="NEGOTIATION",
        score=92,
        category="VERY_HOT",
        score_breakdown_json={"Budget Qualification (High Ticket)": 20, "Location Match Priority": 20, "Specific Property Type Preference": 15, "Digital Campaign Lead": 10, "Site Visit Milestone": 20, "Broker Channel Verification": 0},
        assigned_agent_id=user_agent_1.id,
        assigned_team_id=team_residential.id,
        last_contacted_at=now - timedelta(hours=3),
        next_follow_up_at=now + timedelta(hours=24),
        notes="High intent IT Director at Microsoft. Visited Tower A 5th floor unit on Sunday. Loved the park facing balcony."
    )
    
    # Potential Duplicate of Lead 1
    lead_1_dup = Lead(
        id="lead-102",
        tenant_id=org.id,
        lead_number="PN-10981",
        first_name="Rajesh",
        last_name="Kumar",
        email="rajesh.kumar.tech@gmail.com",
        phone="+91 98666 77889",
        city="Bangalore",
        source="MAGICBRICKS",
        campaign="MagicBricks Featured Projects",
        property_interest="Apex Skyview Residences",
        property_type="APARTMENT",
        budget_min=11000000.0,
        budget_max=15000000.0,
        preferred_location="Whitefield",
        status="NEW",
        stage="NEW",
        score=75,
        category="HOT",
        score_breakdown_json={"Budget Qualification": 15, "Location Match Priority": 20, "Specific Property Type Preference": 15, "Property Portal Lead": 12},
        assigned_agent_id=user_agent_1.id,
        assigned_team_id=team_residential.id,
        is_duplicate=False, # Flagged for merge review
        notes="Inquiry submitted via MagicBricks portal ad."
    )

    lead_2 = Lead(
        id="lead-103",
        tenant_id=org.id,
        lead_number="PN-10452",
        first_name="Ananya",
        last_name="Deshmukh",
        email="ananya.deshmukh@fintech.co",
        phone="+91 98777 88990",
        city="Bangalore",
        source="BROKER",
        referred_broker_id=broker_partner.id,
        campaign="Shri Krishna Elite Client Referral",
        property_interest="Apex Grand Palms - 4BHK Villa",
        property_type="VILLA",
        budget_min=30000000.0, # 3.0 Cr
        budget_max=45000000.0, # 4.5 Cr
        preferred_location="Sarjapur Road",
        status="SITE_VISIT",
        stage="SITE_VISIT",
        score=95,
        category="VERY_HOT",
        score_breakdown_json={"Budget Qualification (High Ticket)": 20, "Location Match Priority": 20, "Specific Property Type Preference": 15, "High-Intent Direct Channel": 15, "Site Visit Milestone": 20, "Broker Channel Verification": 10},
        assigned_agent_id=user_agent_2.id,
        assigned_team_id=team_luxury.id,
        last_contacted_at=now - timedelta(days=1),
        next_follow_up_at=now + timedelta(days=2),
        notes="Referred by Ramesh Gupta. Looking for independent luxury villa with private lawn for joint family."
    )

    lead_3 = Lead(
        id="lead-104",
        tenant_id=org.id,
        lead_number="PN-10678",
        first_name="Karthik",
        last_name="Sundaram",
        email="karthik.sundaram@oracle.com",
        phone="+91 98888 99001",
        city="Bangalore",
        source="META_ADS",
        campaign="Instagram Reels - Skyview Horizon",
        property_interest="Apex Skyview 2BHK",
        property_type="APARTMENT",
        budget_min=8500000.0,
        budget_max=10500000.0,
        preferred_location="Whitefield / Hoodi",
        status="QUALIFIED",
        stage="QUALIFIED",
        score=65,
        category="HOT",
        score_breakdown_json={"Budget Qualification": 15, "Location Match Priority": 20, "Specific Property Type Preference": 15, "Digital Campaign Lead": 10},
        assigned_agent_id=user_agent_1.id,
        assigned_team_id=team_residential.id,
        last_contacted_at=now - timedelta(days=2),
        next_follow_up_at=now + timedelta(days=1),
        notes="First time home buyer. Looking for 2 BHK near Hoodi metro station."
    )
    db.add_all([lead_1, lead_1_dup, lead_2, lead_3])

    # Lead Activities
    act_1 = LeadActivity(
        tenant_id=org.id,
        lead_id=lead_1.id,
        user_id=user_agent_1.id,
        activity_type="CALL",
        title="Requirement Discovery Call (35 mins)",
        description="Detailed discussion on 3 BHK unit options in Tower A. Customer confirmed loan eligibility of ₹1.2 Cr with HDFC Bank.",
        metadata_json={"call_duration_seconds": 2100}
    )
    act_2 = LeadActivity(
        tenant_id=org.id,
        lead_id=lead_1.id,
        user_id=user_agent_1.id,
        activity_type="SITE_VISIT_SCHEDULED",
        title="Site Visit Conducted at Apex Skyview",
        description="Accompanied Mr. Rajesh and his spouse. Showcased Model Flat and actual 5th floor unit A-502.",
        metadata_json={"visit_date": (now - timedelta(days=2)).isoformat(), "unit": "A-502"}
    )
    db.add_all([act_1, act_2])

    # 8. Customer Profile & 360 Requirements
    customer_rajesh = Customer(
        id="cust-5011",
        tenant_id=org.id,
        customer_number="CUST-5011",
        user_id=user_customer.id,
        first_name="Rajesh",
        last_name="Kumar",
        email="rajesh.kumar.tech@gmail.com",
        phone="+91 98666 77889",
        current_address="Flat 402, Oakwood Apartments, Outer Ring Road, Bangalore 560103",
        city="Bangalore",
        occupation="Director of Cloud Engineering",
        company_name="Microsoft R&D India",
        pan_number="ABCDE1234F",
        aadhaar_number="XXXX-XXXX-4592",
        annual_income=4500000.0, # 45 Lakhs / yr
        funding_source="HOME_LOAN",
        pre_approved_loan_amount=12500000.0,
        original_lead_id=lead_1.id,
        assigned_agent_id=user_agent_1.id,
        status="ACTIVE_BUYER",
        notes="High creditworthiness. Prefers higher floor, East facing, Vaastu compliant 3BHK."
    )
    db.add(customer_rajesh)

    req_rajesh = CustomerRequirement(
        id="req-5011-1",
        tenant_id=org.id,
        customer_id=customer_rajesh.id,
        property_type="APARTMENT",
        preferred_locations=["Whitefield", "ITPL", "Kadugodi"],
        budget_min=12000000.0,
        budget_max=16000000.0,
        min_bedrooms=3,
        max_bedrooms=3,
        min_carpet_area_sqft=1250.0,
        max_carpet_area_sqft=1500.0,
        preferred_facing=["EAST", "NORTH_EAST"],
        preferred_floors="MIDDLE_HIGH",
        possession_timeline_months=18,
        amenity_preferences=["Grand Clubhouse (35,000 sq.ft)", "Temperature Controlled Infinity Pool", "EV Charging Bays"],
        purpose="SELF_USE"
    )
    db.add(req_rajesh)

    timeline_1 = CustomerTimelineActivity(
        tenant_id=org.id,
        customer_id=customer_rajesh.id,
        event_type="REQUIREMENT_CAPTURED",
        title="Customer Requirements Profile Formulated",
        description="Captured detailed 3BHK preferences (1300+ sq.ft carpet, East facing, Budget ₹1.5 Cr).",
        actor_id=user_agent_1.id,
        actor_name=user_agent_1.full_name
    )
    timeline_2 = CustomerTimelineActivity(
        tenant_id=org.id,
        customer_id=customer_rajesh.id,
        event_type="UNIT_HELD",
        title="Unit A-502 Placed on Temporary Hold",
        description="Held 3 BHK Unit A-502 in Tower A for 30 minutes to facilitate quotation & token payment checkout.",
        actor_id=user_agent_1.id,
        actor_name=user_agent_1.full_name
    )
    db.add_all([timeline_1, timeline_2])

    # 9. Site Visits
    site_visit_1 = SiteVisit(
        id="sv-2041",
        tenant_id=org.id,
        visit_number="SV-2041",
        customer_id=customer_rajesh.id,
        project_id=proj_skyview.id,
        preferred_unit_id="unit-a-502",
        assigned_agent_id=user_agent_1.id,
        scheduled_date=now - timedelta(days=2),
        visitors_count=3,
        status="COMPLETED",
        feedback_rating=5,
        customer_interest_level="VERY_HIGH",
        feedback_notes="Extremely impressed by the tower lobby design, carpet area layout, and clubhouse amenities.",
        agent_notes="Buyer is motivated. Proceeding to final cost sheet preparation.",
        next_action="ISSUE_QUOTATION"
    )
    site_visit_2 = SiteVisit(
        id="sv-2042",
        tenant_id=org.id,
        visit_number="SV-2042",
        customer_id=customer_rajesh.id,
        project_id=proj_palms.id,
        preferred_unit_id="unit-v-101",
        assigned_agent_id=user_agent_2.id,
        scheduled_date=now + timedelta(days=2),
        visitors_count=2,
        status="SCHEDULED",
        customer_interest_level="HIGH",
        agent_notes="Villa tour arranged with private chauffeur pickup."
    )
    db.add_all([site_visit_1, site_visit_2])

    # 10. Pipeline Opportunities
    opp_1 = Opportunity(
        id="opp-9011",
        tenant_id=org.id,
        opportunity_number="OPP-9011",
        title="Rajesh Kumar - Apex Skyview 3BHK (Unit A-502)",
        customer_id=customer_rajesh.id,
        project_id=proj_skyview.id,
        unit_id="unit-a-502",
        assigned_agent_id=user_agent_1.id,
        stage="NEGOTIATION",
        probability_percentage=85,
        expected_deal_value=14500000.0,
        expected_closing_date=now + timedelta(days=10),
        notes="Draft cost sheet shared. Customer reviewing financing options."
    )
    opp_2 = Opportunity(
        id="opp-9012",
        tenant_id=org.id,
        opportunity_number="OPP-9012",
        title="Ananya Deshmukh - Grand Palms Villa 101",
        customer_id=customer_rajesh.id,
        project_id=proj_palms.id,
        unit_id="unit-v-101",
        assigned_agent_id=user_agent_2.id,
        referred_broker_id=broker_partner.id,
        stage="SITE_VISIT",
        probability_percentage=60,
        expected_deal_value=38500000.0,
        expected_closing_date=now + timedelta(days=25),
        notes="High net-worth prospect referred via Shri Krishna Realty."
    )
    db.add_all([opp_1, opp_2])

    # 11. Follow-ups and Tasks
    fu_1 = FollowUp(
        id="fu-301",
        tenant_id=org.id,
        customer_id=customer_rajesh.id,
        opportunity_id=opp_1.id,
        assigned_user_id=user_agent_1.id,
        follow_up_type="PHONE_CALL",
        due_date=now + timedelta(hours=4),
        status="PENDING",
        title="Finalize Cost Sheet & Payment Schedule with Mr. Rajesh",
        notes="Confirm HDFC home loan sanction letter and booking token payment."
    )
    task_1 = TaskItem(
        id="tsk-401",
        tenant_id=org.id,
        assigned_user_id=user_agent_1.id,
        related_entity_type="BOOKING",
        related_entity_id="bk-2026-0042",
        title="Dispatch Builder-Buyer Agreement for Customer E-Sign",
        description="Verify Aadhaar & PAN KYC uploads before issuing allotment letter.",
        priority="HIGH",
        status="IN_PROGRESS",
        due_date=now + timedelta(days=1)
    )
    db.add_all([fu_1, task_1])

    # 12. Bookings, Milestones & Financial Transactions
    booking_1 = Booking(
        id="bk-2026-0042",
        tenant_id=org.id,
        booking_number="BK-2026-0042",
        customer_id=customer_rajesh.id,
        project_id=proj_skyview.id,
        unit_id="unit-a-1001",
        assigned_agent_id=user_agent_1.id,
        referred_broker_id=broker_partner.id,
        base_price=12250000.0,
        plc_charges=437500.0,
        floor_rise_charges=1050000.0,
        car_parking_charges=400000.0,
        clubhouse_charges=250000.0,
        other_statutory_charges=262500.0,
        discount_amount=150000.0,
        net_taxable_amount=14500000.0,
        gst_tax_amount=725000.0, # 5%
        stamp_duty_estimate=989625.0, # 6.5%
        grand_total_price=16214625.0,
        booking_token_amount=500000.0,
        total_amount_paid=1621462.5, # 10% received
        outstanding_balance=14593162.5,
        status="CONFIRMED",
        payment_schedule_type="CONSTRUCTION_LINKED",
        agreement_signed_date=now - timedelta(days=5),
        allotment_letter_url="/api/v1/documents/allotments/ALLOT-BK-0042.pdf",
        notes="Booking token paid via RTGS. Plinth milestone due in 60 days."
    )
    db.add(booking_1)

    # Milestones for Booking 1
    milestone_schedule = [
        {"name": "On Booking Token", "seq": 1, "pct": 10.0, "amt": 1621462.5, "paid": 1621462.5, "stat": "PAID", "days": -10},
        {"name": "On Agreement Signing", "seq": 2, "pct": 10.0, "amt": 1621462.5, "paid": 0.0, "stat": "DUE", "days": 15},
        {"name": "On Foundation & Plinth", "seq": 3, "pct": 15.0, "amt": 2432193.75, "paid": 0.0, "stat": "UPCOMING", "days": 75},
        {"name": "On 5th Slab Superstructure", "seq": 4, "pct": 15.0, "amt": 2432193.75, "paid": 0.0, "stat": "UPCOMING", "days": 165},
        {"name": "On 10th Slab Superstructure", "seq": 5, "pct": 15.0, "amt": 2432193.75, "paid": 0.0, "stat": "UPCOMING", "days": 255},
        {"name": "On Brickwork & MEP Finishing", "seq": 6, "pct": 15.0, "amt": 2432193.75, "paid": 0.0, "stat": "UPCOMING", "days": 345},
        {"name": "On Flooring & Internal Paint", "seq": 7, "pct": 10.0, "amt": 1621462.5, "paid": 0.0, "stat": "UPCOMING", "days": 435},
        {"name": "On Handover & Possession Notice", "seq": 8, "pct": 10.0, "amt": 1621462.5, "paid": 0.0, "stat": "UPCOMING", "days": 525},
    ]

    for m in milestone_schedule:
        pm = PaymentMilestone(
            id=f"ms-{booking_1.id}-{m['seq']}",
            tenant_id=org.id,
            booking_id=booking_1.id,
            milestone_name=m["name"],
            sequence_order=m["seq"],
            percentage=m["pct"],
            due_amount=m["amt"],
            paid_amount=m["paid"],
            due_date=now + timedelta(days=m["days"]),
            status=m["stat"]
        )
        db.add(pm)

    # Payment Transaction
    txn_1 = PaymentTransaction(
        id="txn-78901",
        tenant_id=org.id,
        booking_id=booking_1.id,
        transaction_number="TXN-78901",
        amount=1621462.5,
        payment_mode="NEFT_RTGS",
        payment_reference="HDFC98432109823",
        bank_name="HDFC Bank (Koramangala Branch)",
        status="VERIFIED",
        receipt_number="RCP-2026-0042",
        receipt_url="/api/v1/finance/receipts/RCP-2026-0042.pdf",
        recorded_by_user_id=user_org_admin.id,
        notes="Token and allotment booking payment verified."
    )
    db.add(txn_1)

    # Commission Record for Broker
    comm_1 = CommissionRecord(
        id="com-2026-102",
        tenant_id=org.id,
        record_number="COM-2026-102",
        booking_id=booking_1.id,
        beneficiary_type="BROKER",
        beneficiary_id=broker_partner.id,
        beneficiary_name=broker_partner.company_name,
        deal_value=16214625.0,
        commission_rate_percentage=2.5,
        total_commission_amount=405365.62,
        tds_deduction_percentage=5.0,
        tds_amount=20268.28,
        net_payable_amount=385097.34,
        paid_amount=200000.0,
        pending_amount=185097.34,
        status="APPROVED",
        approved_by_user_id=user_org_admin.id,
        notes="First tranche 50% released on agreement execution. Balance upon plinth collection."
    )
    db.add(comm_1)

    # 13. Workflow Automation Rules
    wf_1 = WorkflowRule(
        id="wf-rule-hot-lead",
        tenant_id=org.id,
        name="Auto-Escalate Hot Luxury Inquiries to Senior Specialist",
        trigger_event="ON_LEAD_SCORE_HOT",
        conditions_json=[{"field": "budget_max", "operator": ">=", "value": 15000000}],
        actions_json=[
            {"action": "REASSIGN_SENIOR_SPECIALIST"},
            {"action": "CREATE_TASK", "title": "Priority Call: Contact High-Ticket Hot Lead within 1 hour", "priority": "URGENT", "due_days": 1},
            {"action": "SEND_NOTIFICATION", "title": "🔥 Hot High-Ticket Lead Assigned", "type": "URGENT"}
        ],
        is_active=True,
        execution_count=18
    )
    wf_2 = WorkflowRule(
        id="wf-rule-visit-followup",
        tenant_id=org.id,
        name="Post Site Visit 24-Hour Feedback & Follow-up Trigger",
        trigger_event="ON_SITE_VISIT_COMPLETED",
        conditions_json=[],
        actions_json=[
            {"action": "CREATE_TASK", "title": "Generate Itemized Cost Sheet & Call Customer", "priority": "HIGH", "due_days": 1},
            {"action": "SEND_NOTIFICATION", "title": "Site Visit Logged: Prepare Cost Sheet", "type": "INFO"}
        ],
        is_active=True,
        execution_count=32
    )
    db.add_all([wf_1, wf_2])

    # 14. Notifications
    notif_1 = NotificationRecord(
        id="notif-1",
        tenant_id=org.id,
        user_id=user_agent_1.id,
        title="🔥 Hot Lead Assigned: Rajesh Kumar",
        message="Lead PN-10234 scored 92/100 (Very Hot). Budget: ₹1.6 Cr for Apex Skyview.",
        notification_type="URGENT",
        category="LEAD",
        is_read=False
    )
    notif_2 = NotificationRecord(
        id="notif-2",
        tenant_id=org.id,
        user_id=user_agent_1.id,
        title="Booking Payment Verified: BK-2026-0042",
        message="₹16.21 Lakhs received via RTGS for Unit A-1001. Allotment letter ready.",
        notification_type="SUCCESS",
        category="PAYMENT",
        is_read=True
    )
    db.add_all([notif_1, notif_2])

    # 15. Audit Logs
    audit_1 = ImmutableAuditLog(
        id="aud-1001",
        tenant_id=org.id,
        user_id=user_org_admin.id,
        user_name=user_org_admin.full_name,
        action="INVENTORY_STATUS_CHANGED",
        entity_type="PropertyUnit",
        entity_id="unit-a-1001",
        previous_value={"status": "HELD", "held_by": user_agent_1.id},
        new_value={"status": "BOOKED", "booking_id": booking_1.id},
        ip_address="192.168.1.10"
    )
    audit_2 = ImmutableAuditLog(
        id="aud-1002",
        tenant_id=org.id,
        user_id=user_agent_1.id,
        user_name=user_agent_1.full_name,
        action="LEAD_SCORE_CALCULATED",
        entity_type="Lead",
        entity_id=lead_1.id,
        previous_value={"score": 60, "category": "WARM"},
        new_value={"score": 92, "category": "VERY_HOT"},
        ip_address="192.168.1.45"
    )
    db.add_all([audit_1, audit_2])

    db.commit()
    print("PropNexus Enterprise Database seeded successfully!")
