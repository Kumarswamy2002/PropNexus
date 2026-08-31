import os
import asyncio
from contextlib import asynccontextmanager
from fastapi import FastAPI, Request
from fastapi.middleware.cors import CORSMiddleware
from fastapi.staticfiles import StaticFiles
from fastapi.responses import FileResponse, JSONResponse

from backend.app.core.config import settings
from backend.app.core.database import engine, Base, SessionLocal
from backend.app.database.seed_data import seed_database
from backend.app.services.inventory_service import InventoryService

# Import all API Routers
from backend.app.api.v1.auth import router as auth_router
from backend.app.api.v1.organizations import router as org_router
from backend.app.api.v1.leads import router as leads_router
from backend.app.api.v1.customers import router as customers_router
from backend.app.api.v1.properties import router as properties_router
from backend.app.api.v1.inventory import router as inventory_router
from backend.app.api.v1.matching import router as matching_router
from backend.app.api.v1.site_visits import router as site_visits_router
from backend.app.api.v1.pipeline import router as pipeline_router
from backend.app.api.v1.bookings import router as bookings_router
from backend.app.api.v1.finance import router as finance_router
from backend.app.api.v1.commissions import router as commissions_router
from backend.app.api.v1.partners import router as partners_router
from backend.app.api.v1.workflows import router as workflows_router
from backend.app.api.v1.documents import router as documents_router
from backend.app.api.v1.notifications import router as notifications_router
from backend.app.api.v1.analytics import router as analytics_router
from backend.app.api.v1.audit import router as audit_router

# Background Worker for Auto-Sweeping Expired Holds
async def inventory_sweep_worker():
    while True:
        try:
            await asyncio.sleep(60) # Sweep every 60 seconds
            db = SessionLocal()
            released = InventoryService.sweep_expired_holds_in_db(db)
            db.close()
            if released > 0:
                print(f"[DAEMON] Released {released} expired inventory hold(s) back to AVAILABLE.")
        except Exception as e:
            print(f"[DAEMON ERROR] Inventory sweep worker: {e}")

@asynccontextmanager
async def lifespan(app: FastAPI):
    # Startup: Create tables and seed data
    print("Initializing PropNexus Database Schema...")
    Base.metadata.create_all(bind=engine)
    
    db = SessionLocal()
    try:
        seed_database(db)
    finally:
        db.close()

    # Start background hold expiration daemon
    sweep_task = asyncio.create_task(inventory_sweep_worker())
    
    yield
    
    # Shutdown: Cancel background tasks
    sweep_task.cancel()

app = FastAPI(
    title=settings.PROJECT_NAME,
    version=settings.PROJECT_VERSION,
    description="Enterprise Multi-Tenant Real Estate CRM, Inventory, Sales Pipeline, and Finance Engine",
    lifespan=lifespan
)

# CORS
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Include API v1 Routers
api_v1_prefix = settings.API_V1_STR
app.include_router(auth_router, prefix=api_v1_prefix)
app.include_router(org_router, prefix=api_v1_prefix)
app.include_router(leads_router, prefix=api_v1_prefix)
app.include_router(customers_router, prefix=api_v1_prefix)
app.include_router(properties_router, prefix=api_v1_prefix)
app.include_router(inventory_router, prefix=api_v1_prefix)
app.include_router(matching_router, prefix=api_v1_prefix)
app.include_router(site_visits_router, prefix=api_v1_prefix)
app.include_router(pipeline_router, prefix=api_v1_prefix)
app.include_router(bookings_router, prefix=api_v1_prefix)
app.include_router(finance_router, prefix=api_v1_prefix)
app.include_router(commissions_router, prefix=api_v1_prefix)
app.include_router(partners_router, prefix=api_v1_prefix)
app.include_router(workflows_router, prefix=api_v1_prefix)
app.include_router(documents_router, prefix=api_v1_prefix)
app.include_router(notifications_router, prefix=api_v1_prefix)
app.include_router(analytics_router, prefix=api_v1_prefix)
app.include_router(audit_router, prefix=api_v1_prefix)

@app.get("/api/health")
def health_check():
    return {
        "status": "healthy",
        "platform": "PropNexus Enterprise Real Estate CRM",
        "version": settings.PROJECT_VERSION
    }

# Mount static frontend files
frontend_dir = os.path.join(os.path.dirname(os.path.dirname(os.path.dirname(__file__))), "frontend", "static")
if os.path.exists(frontend_dir):
    app.mount("/static", StaticFiles(directory=frontend_dir), name="static")

    @app.get("/")
    async def serve_index():
        return FileResponse(os.path.join(frontend_dir, "index.html"))

    @app.get("/{full_path:path}")
    async def serve_spa_routes(full_path: str):
        # If API route not found, let API return 404
        if full_path.startswith("api/"):
            return JSONResponse(status_code=404, content={"detail": "API endpoint not found"})
        # Otherwise serve SPA index.html for client-side routing
        index_file = os.path.join(frontend_dir, "index.html")
        if os.path.exists(index_file):
            return FileResponse(index_file)
        return JSONResponse(status_code=404, content={"detail": "Frontend not found"})
