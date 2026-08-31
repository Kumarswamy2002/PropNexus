import pytest
from fastapi.testclient import TestClient
from backend.app.main import app

client = TestClient(app)

def test_health_check():
    response = client.get("/api/health")
    assert response.status_code == 200
    data = response.json()
    assert data["status"] == "healthy"
    assert "PropNexus" in data["platform"]

def test_static_frontend_serving():
    response = client.get("/")
    assert response.status_code == 200
    assert "PropNexus" in response.text
    assert "app-root" in response.text

def test_auth_and_persona_switching():
    # 1. Fetch demo users
    response = client.get("/api/v1/auth/users")
    assert response.status_code == 200
    users = response.json()
    assert len(users) >= 4
    
    # 2. Switch to Sales Agent persona
    agent = next(u for u in users if u["role"] == "SALES_AGENT")
    res_switch = client.post("/api/v1/auth/switch-user", json={"user_id": agent["id"]})
    assert res_switch.status_code == 200
    switch_data = res_switch.json()
    assert "access_token" in switch_data
    assert switch_data["user"]["role"] == "SALES_AGENT"

def test_executive_analytics():
    response = client.get("/api/v1/analytics/dashboard")
    assert response.status_code == 200
    data = response.json()
    assert "pipeline" in data
    assert "inventory" in data
    assert "leads" in data
    assert data["pipeline"]["pipeline_value"] > 0

def test_leads_lifecycle_and_scoring():
    # 1. List leads
    res = client.get("/api/v1/leads")
    assert res.status_code == 200
    leads = res.json()
    assert len(leads) >= 1

    # 2. Create high intent lead
    new_lead_payload = {
        "first_name": "Kavita",
        "last_name": "Nair",
        "email": "kavita.nair@example.com",
        "phone": "+91 98888 12345",
        "property_type": "APARTMENT",
        "budget_min": 12000000.0,
        "budget_max": 18000000.0,
        "preferred_location": "Whitefield",
        "source": "GOOGLE_ADS"
    }
    create_res = client.post("/api/v1/leads", json=new_lead_payload)
    assert create_res.status_code == 200
    lead_data = create_res.json()
    assert lead_data["score"] >= 65
    assert lead_data["category"] in ["HOT", "VERY_HOT"]

    # 3. Check duplicate scan
    dup_res = client.get("/api/v1/leads/duplicates/scan")
    assert dup_res.status_code == 200

def test_customer_360():
    customers_res = client.get("/api/v1/customers")
    assert customers_res.status_code == 200
    customers = customers_res.json()
    assert len(customers) >= 1

    first_cust_id = customers[0]["id"]
    c360_res = client.get(f"/api/v1/customers/{first_cust_id}/360")
    assert c360_res.status_code == 200
    c360 = c360_res.json()
    assert "profile" in c360
    assert "timeline" in c360
    assert "requirements" in c360

def test_property_portfolio_and_inventory():
    # 1. Projects
    proj_res = client.get("/api/v1/properties/projects")
    assert proj_res.status_code == 200
    projects = proj_res.json()
    assert len(projects) >= 1
    proj_id = projects[0]["id"]

    # 2. Units matrix
    units_res = client.get(f"/api/v1/inventory/units?project_id={proj_id}")
    assert units_res.status_code == 200
    units = units_res.json()
    assert len(units) >= 1

def test_concurrency_hold_locking():
    # Find available unit
    units_res = client.get("/api/v1/inventory/units")
    units = units_res.json()
    avail_unit = next(u for u in units if u["status"] == "AVAILABLE")

    # Acquire hold
    hold_payload = {
        "unit_id": avail_unit["id"],
        "held_by_user_id": "usr-agent-rahul",
        "customer_id": "cust-5011",
        "duration_minutes": 30
    }
    hold_res = client.post("/api/v1/inventory/hold", json=hold_payload)
    assert hold_res.status_code == 200
    assert hold_res.json()["status"] == "HELD"

    # Conflicting hold by another agent
    conflict_payload = {
        "unit_id": avail_unit["id"],
        "held_by_user_id": "usr-sales-manager",
        "customer_id": "cust-5012",
        "duration_minutes": 30
    }
    conflict_res = client.post("/api/v1/inventory/hold", json=conflict_payload)
    assert conflict_res.status_code == 409 # Conflict

    # Release hold
    rel_payload = {
        "unit_id": avail_unit["id"],
        "user_id": "usr-agent-rahul",
        "force": True
    }
    rel_res = client.post("/api/v1/inventory/release-hold", json=rel_payload)
    assert rel_res.status_code == 200

def test_cost_sheet_quotation_and_agreement():
    units_res = client.get("/api/v1/inventory/units")
    unit_id = units_res.json()[0]["id"]

    # Cost Sheet
    cost_res = client.post("/api/v1/bookings/quotation", json={
        "unit_id": unit_id,
        "discount_amount": 50000.0,
        "custom_parking_count": 1
    })
    assert cost_res.status_code == 200
    cost_sheet = cost_res.json()
    assert cost_sheet["grand_total"] > 0
    assert cost_sheet["gst_amount"] > 0
    assert cost_sheet["stamp_duty_estimate"] > 0

def test_site_visits_and_pipeline():
    # Site Visits
    visits_res = client.get("/api/v1/site-visits")
    assert visits_res.status_code == 200

    # Opportunities
    opps_res = client.get("/api/v1/pipeline/opportunities")
    assert opps_res.status_code == 200
    opps = opps_res.json()
    assert len(opps) >= 1

def test_finance_and_milestone_receipts():
    txns_res = client.get("/api/v1/finance/transactions")
    assert txns_res.status_code == 200
    txns = txns_res.json()
    assert len(txns) >= 1

def test_broker_partners_and_commissions():
    brokers_res = client.get("/api/v1/partners/brokers")
    assert brokers_res.status_code == 200
    brokers = brokers_res.json()
    assert len(brokers) >= 1

    comm_res = client.get("/api/v1/commissions")
    assert comm_res.status_code == 200

def test_workflows_and_audit_trail():
    wf_res = client.get("/api/v1/workflows/rules")
    assert wf_res.status_code == 200
    rules = wf_res.json()
    assert len(rules) >= 1

    audit_res = client.get("/api/v1/audit/logs")
    assert audit_res.status_code == 200
    logs = audit_res.json()
    assert len(logs) >= 1
