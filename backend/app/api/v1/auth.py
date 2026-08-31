from fastapi import APIRouter, Depends, HTTPException, status, Header
from sqlalchemy.orm import Session
from pydantic import BaseModel, EmailStr
from typing import Optional, List, Dict, Any
from backend.app.core.database import get_db
from backend.app.core.security import verify_password, create_access_token, ROLE_PERMISSIONS
from backend.app.models.organization import User, Organization

router = APIRouter(prefix="/auth", tags=["Authentication & RBAC"])

class LoginRequest(BaseModel):
    email: str
    password: str

class SwitchUserRequest(BaseModel):
    user_id: str

@router.post("/login")
def login(req: LoginRequest, db: Session = Depends(get_db)):
    user = db.query(User).filter(User.email == req.email).first()
    if not user:
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="Invalid email or password")
    
    # Check password or allow demo pass
    if req.password != "PropNexus@2026" and not verify_password(req.password, user.hashed_password):
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="Invalid email or password")

    token = create_access_token({"sub": user.id, "role": user.role, "tenant_id": user.tenant_id})
    return {
        "access_token": token,
        "token_type": "bearer",
        "user": {
            "id": user.id,
            "email": user.email,
            "full_name": user.full_name,
            "role": user.role,
            "tenant_id": user.tenant_id,
            "team_id": user.team_id,
            "permissions": ROLE_PERMISSIONS.get(user.role, [])
        }
    }

@router.get("/users")
def get_all_demo_users(db: Session = Depends(get_db)):
    """Returns list of all available system users across roles for easy persona switching."""
    users = db.query(User).all()
    return [{
        "id": u.id,
        "email": u.email,
        "full_name": u.full_name,
        "role": u.role,
        "phone": u.phone,
        "tenant_id": u.tenant_id,
        "team_id": u.team_id
    } for u in users]

@router.post("/switch-user")
def switch_user(req: SwitchUserRequest, db: Session = Depends(get_db)):
    """Instant role/persona switcher for pairing, demos, and testing all 6 stakeholder portals."""
    user = db.query(User).filter(User.id == req.user_id).first()
    if not user:
        raise HTTPException(status_code=404, detail="User not found")

    token = create_access_token({"sub": user.id, "role": user.role, "tenant_id": user.tenant_id})
    return {
        "access_token": token,
        "token_type": "bearer",
        "user": {
            "id": user.id,
            "email": user.email,
            "full_name": user.full_name,
            "role": user.role,
            "tenant_id": user.tenant_id,
            "team_id": user.team_id,
            "permissions": ROLE_PERMISSIONS.get(user.role, [])
        }
    }
