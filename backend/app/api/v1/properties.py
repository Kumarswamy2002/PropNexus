from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session
from pydantic import BaseModel
from typing import Optional, List, Dict, Any
from backend.app.core.database import get_db
from backend.app.models.property import Developer, Project, Tower, PropertyUnit

router = APIRouter(prefix="/properties", tags=["Developer & Project Catalog"])

@router.get("/developers")
def list_developers(db: Session = Depends(get_db)):
    devs = db.query(Developer).all()
    return [{
        "id": d.id,
        "name": d.name,
        "registration_number": d.registration_number,
        "contact_person": d.contact_person,
        "phone": d.phone,
        "email": d.email,
        "description": d.description,
        "project_count": len(d.projects)
    } for d in devs]

@router.get("/projects")
def list_projects(developer_id: Optional[str] = None, city: Optional[str] = None, db: Session = Depends(get_db)):
    query = db.query(Project)
    if developer_id:
        query = query.filter(Project.developer_id == developer_id)
    if city:
        query = query.filter(Project.city == city)
    
    projects = query.all()
    devs_map = {d.id: d.name for d in db.query(Developer).all()}

    return [{
        "id": p.id,
        "name": p.name,
        "code": p.code,
        "developer_id": p.developer_id,
        "developer_name": devs_map.get(p.developer_id, "Apex Group"),
        "rera_number": p.rera_number,
        "project_type": p.project_type,
        "status": p.status,
        "city": p.city,
        "location_area": p.location_area,
        "address": p.address,
        "total_area_acres": p.total_area_acres,
        "total_towers": p.total_towers,
        "total_units": len(p.units),
        "available_units": len([u for u in p.units if u.status == "AVAILABLE"]),
        "base_price_sqft": p.base_price_sqft,
        "amenities": p.amenities,
        "description": p.description,
        "launch_date": p.launch_date.isoformat() if p.launch_date else None,
        "possession_date": p.possession_date.isoformat() if p.possession_date else None
    } for p in projects]

@router.get("/projects/{project_id}")
def get_project_details(project_id: str, db: Session = Depends(get_db)):
    project = db.query(Project).filter(Project.id == project_id).first()
    if not project:
        raise HTTPException(status_code=404, detail="Project not found")

    towers = db.query(Tower).filter(Tower.project_id == project.id).all()
    units = db.query(PropertyUnit).filter(PropertyUnit.project_id == project.id).all()
    devs_map = {d.id: d.name for d in db.query(Developer).all()}

    return {
        "project": {
            "id": project.id,
            "name": project.name,
            "code": project.code,
            "developer_name": devs_map.get(project.developer_id, "Apex Group"),
            "rera_number": project.rera_number,
            "project_type": project.project_type,
            "status": project.status,
            "city": project.city,
            "location_area": project.location_area,
            "address": project.address,
            "base_price_sqft": project.base_price_sqft,
            "floor_rise_charge_per_floor": project.floor_rise_charge_per_floor,
            "car_parking_charge": project.car_parking_charge,
            "clubhouse_charge": project.clubhouse_charge,
            "gst_percentage": project.gst_percentage,
            "amenities": project.amenities,
            "description": project.description
        },
        "towers": [{
            "id": t.id,
            "name": t.name,
            "code": t.code,
            "total_floors": t.total_floors,
            "construction_stage": t.construction_stage,
            "unit_count": len([u for u in units if u.tower_id == t.id])
        } for t in towers],
        "inventory_summary": {
            "total": len(units),
            "available": len([u for u in units if u.status == "AVAILABLE"]),
            "held": len([u for u in units if u.status == "HELD"]),
            "booked": len([u for u in units if u.status == "BOOKED"]),
            "sold": len([u for u in units if u.status == "SOLD"])
        }
    }
