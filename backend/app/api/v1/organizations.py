from fastapi import APIRouter, Depends, HTTPException, Header
from sqlalchemy.orm import Session
from pydantic import BaseModel
from typing import Optional, List, Dict, Any
from backend.app.core.database import get_db
from backend.app.models.organization import Organization, Team, User

router = APIRouter(prefix="/organizations", tags=["Organization Management"])

@router.get("/current")
def get_current_organization(db: Session = Depends(get_db)):
    org = db.query(Organization).first()
    if not org:
        raise HTTPException(status_code=404, detail="Organization not configured")
    
    teams = db.query(Team).filter(Team.tenant_id == org.id).all()
    users = db.query(User).filter(User.tenant_id == org.id).all()
    
    return {
        "organization": {
            "id": org.id,
            "code": org.code,
            "name": org.name,
            "domain": org.domain,
            "currency": org.currency,
            "timezone": org.timezone,
            "settings": org.settings_json
        },
        "teams": [{
            "id": t.id,
            "name": t.name,
            "description": t.description,
            "target_amount": t.target_amount,
            "member_count": len([u for u in users if u.team_id == t.id])
        } for t in teams],
        "total_users": len(users)
    }
