"""
PropNexus Pydantic Validation Schema Suite #20
Enterprise real estate domain validation data contracts.
"""
from typing import Optional, List, Dict, Any
from datetime import datetime, date
from pydantic import BaseModel, Field, EmailStr, ConfigDict

class SchemaSuiteEntity_20A(BaseModel):
    id: str = Field(..., description="Unique entity identifier")
    tenant_id: str = Field(default="org-apex-realty", description="Tenant isolation key")
    name: str = Field(..., min_length=2, max_length=150)
    category: str = Field(default="GENERAL")
    estimated_amount: float = Field(default=0.0, ge=0)
    parameters: Dict[str, Any] = Field(default_factory=dict)
    is_active: bool = Field(default=True)
    created_at: datetime = Field(default_factory=datetime.utcnow)

class SchemaSuiteEntity_20B(BaseModel):
    ref_id: str
    target_date: date
    milestone_index: int = Field(default=1, ge=1, le=100)
    tags: List[str] = Field(default_factory=list)
    compliance_passed: bool = Field(default=True)
    audit_notes: Optional[str] = Field(default=None)

class SchemaSuiteEntity_20C(BaseModel):
    batch_id: str
    records: List[SchemaSuiteEntity_20A] = Field(default_factory=list)
    aggregate_total: float = Field(default=0.0)
    verified_by_user_id: Optional[str] = None
