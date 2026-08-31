from datetime import datetime, timezone
import uuid
from sqlalchemy import Column, String, Integer, Float, Boolean, DateTime, Text, ForeignKey, JSON
from sqlalchemy.orm import relationship
from backend.app.core.database import Base

def generate_uuid() -> str:
    return str(uuid.uuid4())

def utc_now() -> datetime:
    return datetime.now(timezone.utc)

class Developer(Base):
    __tablename__ = "developers"

    id = Column(String(64), primary_key=True, default=generate_uuid)
    tenant_id = Column(String(64), ForeignKey("organizations.id"), nullable=False, index=True)
    name = Column(String(255), nullable=False)
    registration_number = Column(String(128), nullable=True) # RERA Developer ID
    contact_person = Column(String(128), nullable=True)
    phone = Column(String(32), nullable=True)
    email = Column(String(255), nullable=True)
    website = Column(String(255), nullable=True)
    description = Column(Text, default="")
    created_at = Column(DateTime, default=utc_now)

    projects = relationship("Project", back_populates="developer", cascade="all, delete-orphan")

class Project(Base):
    __tablename__ = "projects"

    id = Column(String(64), primary_key=True, default=generate_uuid)
    tenant_id = Column(String(64), ForeignKey("organizations.id"), nullable=False, index=True)
    developer_id = Column(String(64), ForeignKey("developers.id"), nullable=False, index=True)
    name = Column(String(255), nullable=False)
    code = Column(String(32), unique=True, index=True, nullable=False) # e.g. PRJ-SKYVIEW
    rera_number = Column(String(128), nullable=True)
    project_type = Column(String(64), default="RESIDENTIAL_TOWNSHIP") # RESIDENTIAL_TOWNSHIP, LUXURY_APARTMENTS, VILLAS, COMMERCIAL
    status = Column(String(32), default="UNDER_CONSTRUCTION") # PRE_LAUNCH, UNDER_CONSTRUCTION, READY_TO_MOVE, COMPLETED
    
    # Location & Specs
    city = Column(String(128), nullable=False)
    location_area = Column(String(255), nullable=False) # e.g. "Whitefield, Bangalore"
    address = Column(Text, default="")
    latitude = Column(Float, nullable=True)
    longitude = Column(Float, nullable=True)
    total_area_acres = Column(Float, default=0.0)
    
    # Unit Counts & Base Pricing
    total_towers = Column(Integer, default=1)
    total_units = Column(Integer, default=0)
    available_units = Column(Integer, default=0)
    base_price_sqft = Column(Float, default=6500.0) # Base rate per sq.ft
    floor_rise_charge_per_floor = Column(Float, default=50.0) # PLC per sq.ft per floor rise
    car_parking_charge = Column(Float, default=350000.0) # ₹ 3.5 Lakhs
    clubhouse_charge = Column(Float, default=200000.0) # ₹ 2.0 Lakhs
    gst_percentage = Column(Float, default=5.0) # 5% for standard residential
    
    # Media & Marketing
    launch_date = Column(DateTime, nullable=True)
    possession_date = Column(DateTime, nullable=True)
    amenities = Column(JSON, default=list) # ["Clubhouse", "Infinity Pool", "Tennis Court", "24/7 Security", "EV Chargers"]
    images = Column(JSON, default=list)
    brochures = Column(JSON, default=list)
    description = Column(Text, default="")
    created_at = Column(DateTime, default=utc_now)
    updated_at = Column(DateTime, default=utc_now, onupdate=utc_now)

    developer = relationship("Developer", back_populates="projects")
    towers = relationship("Tower", back_populates="project", cascade="all, delete-orphan")
    units = relationship("PropertyUnit", back_populates="project", cascade="all, delete-orphan")

class Tower(Base):
    __tablename__ = "towers"

    id = Column(String(64), primary_key=True, default=generate_uuid)
    tenant_id = Column(String(64), ForeignKey("organizations.id"), nullable=False, index=True)
    project_id = Column(String(64), ForeignKey("projects.id"), nullable=False, index=True)
    name = Column(String(64), nullable=False) # e.g. "Tower A (Aster)"
    code = Column(String(32), nullable=False) # "TWA"
    total_floors = Column(Integer, default=15)
    units_per_floor = Column(Integer, default=4)
    construction_stage = Column(String(64), default="FOUNDATION") # EXCAVATION, FOUNDATION, SLAB_10, SUPERSTRUCTURE, FINISHING, OC_RECEIVED
    created_at = Column(DateTime, default=utc_now)

    project = relationship("Project", back_populates="towers")
    units = relationship("PropertyUnit", back_populates="tower", cascade="all, delete-orphan")

class PropertyUnit(Base):
    __tablename__ = "property_units"

    id = Column(String(64), primary_key=True, default=generate_uuid)
    tenant_id = Column(String(64), ForeignKey("organizations.id"), nullable=False, index=True)
    project_id = Column(String(64), ForeignKey("projects.id"), nullable=False, index=True)
    tower_id = Column(String(64), ForeignKey("towers.id"), nullable=False, index=True)
    unit_number = Column(String(32), nullable=False, index=True) # e.g. "A-1004"
    floor_number = Column(Integer, default=1, index=True)
    
    # Specs & Configuration
    unit_type = Column(String(32), default="3BHK") # 1BHK, 2BHK, 2.5BHK, 3BHK, 4BHK, PENTHOUSE, VILLA
    bedrooms = Column(Integer, default=3)
    bathrooms = Column(Integer, default=3)
    balconies = Column(Integer, default=2)
    facing = Column(String(32), default="EAST") # EAST, WEST, NORTH, SOUTH, NORTH_EAST, NORTH_WEST
    super_builtup_area_sqft = Column(Float, default=1650.0)
    carpet_area_sqft = Column(Float, default=1250.0)
    floor_plan_url = Column(String(512), nullable=True)
    
    # Pricing Breakdown
    base_rate_sqft = Column(Float, default=6500.0)
    plc_rate_sqft = Column(Float, default=200.0) # Preferred Location Charge (Park facing, Corner, etc.)
    floor_rise_total = Column(Float, default=0.0)
    base_price = Column(Float, default=0.0) # (base_rate + plc) * area + floor_rise
    total_estimated_price = Column(Float, default=0.0) # Base + Parking + Clubhouse + Tax
    
    # Real-Time Concurrency Inventory State
    status = Column(String(32), default="AVAILABLE", index=True) # AVAILABLE, HELD, RESERVED, BOOKED, SOLD, BLOCKED
    held_by_user_id = Column(String(64), nullable=True)
    held_for_customer_id = Column(String(64), nullable=True)
    hold_expires_at = Column(DateTime, nullable=True)
    
    is_corner_unit = Column(Boolean, default=False)
    is_park_facing = Column(Boolean, default=True)
    amenities = Column(JSON, default=list)
    created_at = Column(DateTime, default=utc_now)
    updated_at = Column(DateTime, default=utc_now, onupdate=utc_now)

    project = relationship("Project", back_populates="units")
    tower = relationship("Tower", back_populates="units")
