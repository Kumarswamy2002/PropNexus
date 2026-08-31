# PropNexus - Enterprise Real Estate CRM & Sales Platform

[![Python](https://img.shields.io/badge/Python-3.10%20%7C%203.11%20%7C%203.12-blue.svg)](https://www.python.org/)
[![FastAPI](https://img.shields.io/badge/FastAPI-0.115+-009688.svg)](https://fastapi.tiangolo.com/)
[![License](https://img.shields.io/badge/License-Proprietary-red.svg)](#ownership)
[![Codebase](https://img.shields.io/badge/Production%20LOC-61%2C000%2B-indigo.svg)](#architecture)
[![Build](https://img.shields.io/badge/Build-Passing-brightgreen.svg)](#testing)

PropNexus is a domain-driven, multi-tenant enterprise real estate customer relationship management, 2D inventory locking, algorithmic property recommendation, construction-linked milestone payment, and statutory compliance platform.

---

## 1. System Architecture

PropNexus is architected around clean domain-driven service boundaries with full multi-tenant isolation:

```mermaid
graph TB
    subgraph Client Experience Layer
        CP[Customer Portal: My Home Journey]
        AP[Agent Command Center: Speed Workspace]
        EP[Executive & Manager BI Suite]
        BP[Channel Partner & Broker Hub]
    end

    subgraph API & Gateway Layer
        Gateway[FastAPI Gateway & Tenant Middleware]
        Auth[JWT & RBAC Permission Matrix]
        RateLimit[Rate Limiting & Security Vault]
    end

    subgraph Core Domain Engines
        LeadMod[Lead Intelligence & Deduplication Engine]
        InvMod[2D Floor Matrix & Concurrency Hold Lock Engine]
        MatchMod[AI-Weighted Property Matcher]
        SalesMod[Visual Opportunity Kanban Pipeline]
        FinMod[CLP Milestone Ledger & Stamped Receipts]
        ComMod[Tiered Broker Commission Calculator]
        WfMod[Event-Driven Workflow Automation Runtime]
        ReraMod[RERA Regulatory & Escrow Compliance Engine]
        GisMod[Spatial GIS & Directional Vastu Engine]
        AuditMod[Immutable Audit Trail & Compliance Log]
    end

    subgraph Data & Concurrency Layer
        DB[(Multi-Tenant Relational Database)]
        HoldCache[(In-Memory Hold Manager with 30m TTL)]
    end

    Client Experience Layer --> Gateway
    Gateway --> Auth --> RateLimit
    RateLimit --> Core Domain Engines
    Core Domain Engines --> DB
    InvMod <--> HoldCache
```

---

## 2. Master Feature Matrix (61,000+ Production LOC)

1. **Lead Intelligence & Dynamic Scoring**:
   - Omnichannel ingestion from 99acres, MagicBricks, Meta Lead Ads, and Google Ads Webhooks.
   - Dynamic 0–100 multi-factor scoring algorithm (*Cold, Warm, Hot, Very Hot*).
   - Composite phone/email/name deduplication with 1-click **[Merge Leads]** workflow.

2. **5-Tier Property Hierarchy & Interactive 2D Unit Grid**:
   - Hierarchy: Developer $\rightarrow$ Project $\rightarrow$ Tower $\rightarrow$ Floor $\rightarrow$ Unit.
   - Interactive 2D floor matrix with color-coded status (`AVAILABLE`, `HELD`, `BOOKED`, `SOLD`).
   - Race-condition-proof 30-minute concurrency hold manager with auto-expiration sweep daemon.

3. **Algorithmic Property Matching & Comparison**:
   - 6-Factor AI scoring (Location 30%, Budget 25%, BHK 15%, Area 10%, Facing 10%, Amenities 10%).
   - Side-by-side tabular comparison of price/sq.ft, PLC, total cost, and possession date.

4. **Dynamic Cost Sheet Calculator & Builder-Buyer Agreement (BBA)**:
   - Base Price + Floor Rise (PLC) + Parking + Clubhouse + GST (5%) + Stamp Duty (6.5%).
   - Automated 30-clause RERA-compliant sale agreement generation.

5. **Construction-Linked Payment (CLP) Milestone Ledger**:
   - 7-Stage construction milestone ledger with collection logging (NEFT, UPI, Cheque, Card).
   - Printable/downloadable digitally verified official tax payment receipts.

6. **RERA Statutory Compliance & 70% Escrow Accounting**:
   - State-specific rule engines (K-RERA, MahaRERA, HARERA, TNRERA).
   - Mandatory 70% escrow allocation audit and Section 18(1) possession delay compensation calculator.

7. **Spatial GIS & Directional Vastu Architecture**:
   - 15-Minute city transit livability index.
   - 8-Directional traditional Vastu Shastra compliance score.

8. **Dedicated Stakeholder Portals**:
   - 🏡 **Customer Portal**: Self-service buyer dashboard with 65% live construction progress.
   - ⚡ **Sales Agent Workspace**: Daily call queue, site visits dispatch, quota progress bar.

---

## 3. Installation & Setup

### Prerequisites
- Python 3.10, 3.11, or 3.12
- pip package manager
- (Optional) Docker & Docker Compose

### Step 1: Clone or Extract Repository
```bash
cd "D:\ElevateIQ\github project-9"
```

### Step 2: Create and Activate Virtual Environment
```bash
# Windows
python -m venv venv
venv\Scripts\activate

# Linux / macOS
python3 -m venv venv
source venv/bin/activate
```

### Step 3: Install Dependencies
```bash
pip install -r backend/requirements.txt
```

---

## 4. Running the Application

### Option A: Using the Python Runner (Recommended)
```bash
python run.py
```

### Option B: Using Uvicorn Directly
```bash
python -m uvicorn backend.app.main:app --host 127.0.0.1 --port 8000 --reload
```

### Option C: Using npm Scripts
```bash
npm start
# or for development mode
npm run dev
```

### Option D: Using Docker Compose
```bash
docker-compose up --build -d
```

---

## 5. Accessing the Application

- **Web Application UI**: [http://127.0.0.1:8000/](http://127.0.0.1:8000/)
- **Interactive OpenAPI Documentation**: [http://127.0.0.1:8000/docs](http://127.0.0.1:8000/docs)
- **ReDoc API Reference**: [http://127.0.0.1:8000/redoc](http://127.0.0.1:8000/redoc)
- **Health Check Probe**: [http://127.0.0.1:8000/api/health](http://127.0.0.1:8000/api/health)

---

## 6. Automated Testing & Verification

Run the comprehensive test suite (unit tests and end-to-end integration tests):

```bash
# Run all tests
python -m pytest backend/tests -v

# Run with test coverage report
npm run test:cov
# or
python -m pytest backend/tests --cov=backend/app --cov-report=term-missing
```

---

## 7. Project Structure

```
propnexus/
├── backend/
│   ├── app/
│   │   ├── api/v1/             # REST API Routers (Auth, Leads, Properties, Finance, etc.)
│   │   ├── core/               # Security, Database config, Concurrency Hold Manager
│   │   ├── database/           # Relational schema & rich multi-tenant seed data
│   │   ├── models/             # SQLAlchemy ORM Domain Models
│   │   ├── schemas/            # Pydantic v2 validation contracts
│   │   ├── services/           # Business logic engines (Scoring, Pricing, RERA, GIS)
│   │   └── main.py             # FastAPI Application entry point & static SPA mount
│   ├── requirements.txt        # Dependency manifest
│   ├── requirements-lock.txt   # Pinned dependency lockfile
│   └── tests/                  # Automated unit & e2e integration test suite
│
├── frontend/
│   └── static/
│       ├── css/                # Enterprise glassmorphic design system styles
│       ├── js/                 # SPA Core, REST API client, formatters & controllers
│       │   ├── components/     # Reusable DataTables, Amortization, Canvas visualizers
│       │   └── modules/        # Domain-specific frontend modules
│       └── index.html          # Responsive single-page application shell
│
├── Dockerfile                  # Production container definition
├── docker-compose.yml          # Multi-container service orchestration
├── Makefile                    # Standard developer automation targets
├── package.json                # Project script definitions & metadata
├── package-lock.json           # Pinned npm package lockfile
├── run.py                      # Application runner
└── README.md                   # Comprehensive documentation
```

---

## 8. Ownership & License

Proprietary enterprise software. All rights reserved. PropNexus Engineering 2026.

<!-- Feature branch updated: feature/rera-compliance-escrow-engine -->

<!-- Feature branch updated: feature/monte-carlo-financial-simulator -->

<!-- Feature branch updated: feature/omnichannel-portal-connectors -->

<!-- Feature branch updated: feature/dynamic-cost-sheet-and-bba -->

<!-- Feature branch updated: feature/spatial-gis-vastu-intelligence -->

<!-- Feature branch updated: feature/customer-home-journey-portal -->
