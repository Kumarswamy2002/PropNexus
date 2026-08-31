from typing import Dict, Any, Optional, Tuple, List
from datetime import datetime, timezone, timedelta
from sqlalchemy.orm import Session
from backend.app.models.property import PropertyUnit
from backend.app.core.hold_manager import inventory_hold_manager
from backend.app.core.events import event_bus

class InventoryService:
    """
    Manages Unit Inventory State Machine & Temporary Concurrency Holds:
    AVAILABLE -> HELD -> RESERVED -> BOOKED -> SOLD
    """
    @staticmethod
    def hold_unit(db: Session, unit_id: str, user_id: str, customer_id: str, tenant_id: str, duration_minutes: int = 30) -> Tuple[bool, str, Optional[PropertyUnit]]:
        unit = db.query(PropertyUnit).filter(PropertyUnit.id == unit_id, PropertyUnit.tenant_id == tenant_id).first()
        if not unit:
            return False, "Property unit not found", None

        if unit.status in ["BOOKED", "SOLD", "BLOCKED"]:
            return False, f"Unit is already {unit.status.lower()} and cannot be held", unit

        # Acquire lock in thread-safe hold manager
        success, msg, hold_data = inventory_hold_manager.acquire_hold(
            unit_id=unit_id,
            held_by_user_id=user_id,
            customer_id=customer_id,
            tenant_id=tenant_id,
            custom_ttl=duration_minutes * 60
        )

        if not success:
            return False, msg, unit

        # Update DB unit status
        unit.status = "HELD"
        unit.held_by_user_id = user_id
        unit.held_for_customer_id = customer_id
        unit.hold_expires_at = datetime.now(timezone.utc) + timedelta(minutes=duration_minutes)
        db.commit()
        db.refresh(unit)

        # Trigger domain event
        # event_bus.publish can be called asynchronously
        return True, msg, unit

    @staticmethod
    def release_hold(db: Session, unit_id: str, user_id: Optional[str] = None, force: bool = False) -> Tuple[bool, str, Optional[PropertyUnit]]:
        unit = db.query(PropertyUnit).filter(PropertyUnit.id == unit_id).first()
        if not unit:
            return False, "Property unit not found", None

        success, msg = inventory_hold_manager.release_hold(unit_id=unit_id, user_id=user_id, force=force)
        if not success:
            return False, msg, unit

        if unit.status == "HELD":
            unit.status = "AVAILABLE"
            unit.held_by_user_id = None
            unit.held_for_customer_id = None
            unit.hold_expires_at = None
            db.commit()
            db.refresh(unit)

        return True, "Unit hold released and marked AVAILABLE", unit

    @staticmethod
    def mark_booked(db: Session, unit_id: str) -> PropertyUnit:
        unit = db.query(PropertyUnit).filter(PropertyUnit.id == unit_id).first()
        if unit:
            inventory_hold_manager.release_hold(unit_id, force=True)
            unit.status = "BOOKED"
            unit.hold_expires_at = None
            db.commit()
            db.refresh(unit)
        return unit

    @staticmethod
    def mark_sold(db: Session, unit_id: str) -> PropertyUnit:
        unit = db.query(PropertyUnit).filter(PropertyUnit.id == unit_id).first()
        if unit:
            unit.status = "SOLD"
            db.commit()
            db.refresh(unit)
        return unit

    @staticmethod
    def sweep_expired_holds_in_db(db: Session) -> int:
        """Sweeps database for expired holds and releases them back to AVAILABLE."""
        now = datetime.now(timezone.utc)
        expired_units = db.query(PropertyUnit).filter(
            PropertyUnit.status == "HELD",
            PropertyUnit.hold_expires_at <= now
        ).all()

        count = 0
        for unit in expired_units:
            inventory_hold_manager.release_hold(unit.id, force=True)
            unit.status = "AVAILABLE"
            unit.held_by_user_id = None
            unit.held_for_customer_id = None
            unit.hold_expires_at = None
            count += 1
        
        if count > 0:
            db.commit()
        return count
