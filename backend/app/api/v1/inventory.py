from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy.orm import Session
from pydantic import BaseModel
from typing import Optional, List, Dict, Any
from datetime import datetime, timezone
from backend.app.core.database import get_db
from backend.app.models.property import PropertyUnit, Project, Tower
from backend.app.models.customer import Customer
from backend.app.services.inventory_service import InventoryService
from backend.app.services.workflow_service import AuditLoggingService

router = APIRouter(prefix="/inventory", tags=["Real-time Inventory & Concurrency Locking"])

class HoldUnitRequest(BaseModel):
    unit_id: str
    held_by_user_id: str
    customer_id: str
    duration_minutes: int = 30

class ReleaseHoldRequest(BaseModel):
    unit_id: str
    user_id: Optional[str] = None
    force: bool = False

@router.get("/units")
def list_units_matrix(
    project_id: Optional[str] = None,
    tower_id: Optional[str] = None,
    status: Optional[str] = None,
    unit_type: Optional[str] = None,
    db: Session = Depends(get_db)
):
    # Sweep expired holds before returning live inventory
    InventoryService.sweep_expired_holds_in_db(db)

    query = db.query(PropertyUnit)
    if project_id:
        query = query.filter(PropertyUnit.project_id == project_id)
    if tower_id:
        query = query.filter(PropertyUnit.tower_id == tower_id)
    if status:
        query = query.filter(PropertyUnit.status == status)
    if unit_type:
        query = query.filter(PropertyUnit.unit_type == unit_type)

    units = query.order_by(PropertyUnit.floor_number.desc(), PropertyUnit.unit_number.asc()).all()
    projects_map = {p.id: p.name for p in db.query(Project).all()}
    towers_map = {t.id: t.name for t in db.query(Tower).all()}

    def _get_hold_remaining(dt, status):
        if not dt or status != "HELD":
            return 0
        if dt.tzinfo is None:
            dt = dt.replace(tzinfo=timezone.utc)
        return max(0, int((dt - datetime.now(timezone.utc)).total_seconds()))

    return [{
        "id": u.id,
        "unit_number": u.unit_number,
        "floor_number": u.floor_number,
        "unit_type": u.unit_type,
        "bedrooms": u.bedrooms,
        "bathrooms": u.bathrooms,
        "facing": u.facing,
        "super_builtup_area_sqft": u.super_builtup_area_sqft,
        "carpet_area_sqft": u.carpet_area_sqft,
        "base_rate_sqft": u.base_rate_sqft,
        "plc_rate_sqft": u.plc_rate_sqft,
        "base_price": u.base_price,
        "total_estimated_price": u.total_estimated_price,
        "status": u.status, # AVAILABLE, HELD, BOOKED, SOLD
        "is_corner_unit": u.is_corner_unit,
        "is_park_facing": u.is_park_facing,
        "project_id": u.project_id,
        "project_name": projects_map.get(u.project_id, "Project"),
        "tower_id": u.tower_id,
        "tower_name": towers_map.get(u.tower_id, "Tower"),
        "hold_expires_at": u.hold_expires_at.isoformat() if u.hold_expires_at else None,
        "hold_remaining_seconds": _get_hold_remaining(u.hold_expires_at, u.status)
    } for u in units]

@router.post("/hold")
def hold_unit(req: HoldUnitRequest, db: Session = Depends(get_db)):
    success, msg, unit = InventoryService.hold_unit(
        db=db,
        unit_id=req.unit_id,
        user_id=req.held_by_user_id,
        customer_id=req.customer_id,
        tenant_id="org-apex-realty",
        duration_minutes=req.duration_minutes
    )
    if not success:
        raise HTTPException(status_code=409, detail=msg) # 409 Conflict for concurrency lock

    AuditLoggingService.log(
        db, tenant_id="org-apex-realty",
        action="INVENTORY_HELD",
        entity_type="PropertyUnit",
        entity_id=unit.id,
        user_id=req.held_by_user_id,
        new_value={"status": "HELD", "hold_minutes": req.duration_minutes, "customer_id": req.customer_id}
    )

    return {
        "message": msg,
        "unit_id": unit.id,
        "status": unit.status,
        "hold_expires_at": unit.hold_expires_at.isoformat() if unit.hold_expires_at else None,
        "duration_minutes": req.duration_minutes
    }

@router.post("/release-hold")
def release_unit_hold(req: ReleaseHoldRequest, db: Session = Depends(get_db)):
    success, msg, unit = InventoryService.release_hold(
        db=db,
        unit_id=req.unit_id,
        user_id=req.user_id,
        force=req.force
    )
    if not success:
        raise HTTPException(status_code=403, detail=msg)

    AuditLoggingService.log(
        db, tenant_id="org-apex-realty",
        action="INVENTORY_RELEASED",
        entity_type="PropertyUnit",
        entity_id=req.unit_id,
        user_id=req.user_id,
        new_value={"status": "AVAILABLE"}
    )

    return {"message": msg, "unit_id": req.unit_id, "status": "AVAILABLE"}
