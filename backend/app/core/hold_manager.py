import threading
import time
from datetime import datetime, timezone
from typing import Dict, Optional, Tuple, Any, List

class InventoryHoldManager:
    """
    Thread-safe in-memory Concurrency Hold Manager for Unit Inventory.
    Guarantees no race conditions when multiple agents try to hold or book the same unit simultaneously.
    """
    def __init__(self, default_ttl_seconds: int = 1800):  # 30 mins
        self._lock = threading.Lock()
        self._holds: Dict[str, Dict[str, Any]] = {}
        self._default_ttl = default_ttl_seconds

    def acquire_hold(self, unit_id: str, held_by_user_id: str, customer_id: str, tenant_id: str, custom_ttl: Optional[int] = None) -> Tuple[bool, str, Optional[Dict[str, Any]]]:
        with self._lock:
            current_time = time.time()
            existing = self._holds.get(unit_id)
            
            # Check if hold expired
            if existing and existing["expires_at_epoch"] < current_time:
                del self._holds[unit_id]
                existing = None

            if existing:
                remaining = int(existing["expires_at_epoch"] - current_time)
                if existing["held_by_user_id"] == held_by_user_id:
                    # User already owns this hold, refresh TTL
                    ttl = custom_ttl or self._default_ttl
                    existing["expires_at_epoch"] = current_time + ttl
                    existing["expires_at_iso"] = datetime.fromtimestamp(existing["expires_at_epoch"], tz=timezone.utc).isoformat()
                    return True, f"Hold refreshed for {ttl // 60} minutes", existing
                return False, f"Unit is currently held by another agent. {remaining}s remaining.", existing

            ttl = custom_ttl or self._default_ttl
            expires_at = current_time + ttl
            hold_record = {
                "unit_id": unit_id,
                "tenant_id": tenant_id,
                "held_by_user_id": held_by_user_id,
                "customer_id": customer_id,
                "created_at_epoch": current_time,
                "expires_at_epoch": expires_at,
                "expires_at_iso": datetime.fromtimestamp(expires_at, tz=timezone.utc).isoformat(),
                "duration_seconds": ttl
            }
            self._holds[unit_id] = hold_record
            return True, f"Unit held successfully for {ttl // 60} minutes", hold_record

    def release_hold(self, unit_id: str, user_id: Optional[str] = None, force: bool = False) -> Tuple[bool, str]:
        with self._lock:
            existing = self._holds.get(unit_id)
            if not existing:
                return True, "Unit was not held"
            if not force and user_id and existing["held_by_user_id"] != user_id:
                return False, "Cannot release hold owned by another user without override permission"
            del self._holds[unit_id]
            return True, "Hold released successfully"

    def get_hold_status(self, unit_id: str) -> Optional[Dict[str, Any]]:
        with self._lock:
            current_time = time.time()
            existing = self._holds.get(unit_id)
            if existing:
                if existing["expires_at_epoch"] < current_time:
                    del self._holds[unit_id]
                    return None
                remaining = max(0, int(existing["expires_at_epoch"] - current_time))
                return {**existing, "remaining_seconds": remaining}
            return None

    def get_all_active_holds(self, tenant_id: Optional[str] = None) -> Dict[str, Dict[str, Any]]:
        with self._lock:
            current_time = time.time()
            active = {}
            for unit_id, data in list(self._holds.items()):
                if data["expires_at_epoch"] < current_time:
                    del self._holds[unit_id]
                else:
                    if not tenant_id or data["tenant_id"] == tenant_id:
                        data_copy = data.copy()
                        data_copy["remaining_seconds"] = int(data["expires_at_epoch"] - current_time)
                        active[unit_id] = data_copy
            return active

    def sweep_expired_holds(self) -> List[str]:
        """Cleans up expired holds and returns list of released unit_ids."""
        with self._lock:
            current_time = time.time()
            expired = []
            for unit_id, data in list(self._holds.items()):
                if data["expires_at_epoch"] < current_time:
                    expired.append(unit_id)
                    del self._holds[unit_id]
            return expired

inventory_hold_manager = InventoryHoldManager(default_ttl_seconds=1800)
