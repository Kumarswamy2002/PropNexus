from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session
from pydantic import BaseModel
from typing import Optional, List, Dict, Any
from backend.app.core.database import get_db
from backend.app.models.audit import DocumentVault

router = APIRouter(prefix="/documents", tags=["Document Vault & E-Sign"])

class UploadDocumentRequest(BaseModel):
    entity_type: str # CUSTOMER, PROPERTY, BOOKING, BROKER, PROJECT
    entity_id: str
    title: str
    doc_type: str # KYC_PAN, KYC_AADHAAR, ALLOTMENT_LETTER, SALE_AGREEMENT, PAYMENT_RECEIPT, FLOOR_PLAN
    file_path: str
    uploaded_by_user_id: Optional[str] = None
    is_customer_visible: bool = True

@router.get("")
def list_documents(
    entity_type: Optional[str] = None,
    entity_id: Optional[str] = None,
    doc_type: Optional[str] = None,
    db: Session = Depends(get_db)
):
    query = db.query(DocumentVault)
    if entity_type:
        query = query.filter(DocumentVault.entity_type == entity_type)
    if entity_id:
        query = query.filter(DocumentVault.entity_id == entity_id)
    if doc_type:
        query = query.filter(DocumentVault.doc_type == doc_type)

    docs = query.order_by(DocumentVault.created_at.desc()).all()
    return [{
        "id": d.id,
        "entity_type": d.entity_type,
        "entity_id": d.entity_id,
        "title": d.title,
        "doc_type": d.doc_type,
        "file_path": d.file_path,
        "version": d.version,
        "status": d.status,
        "is_customer_visible": d.is_customer_visible,
        "created_at": d.created_at.isoformat() if d.created_at else None
    } for d in docs]

@router.post("")
def upload_document(req: UploadDocumentRequest, db: Session = Depends(get_db)):
    doc = DocumentVault(
        tenant_id="org-apex-realty",
        entity_type=req.entity_type,
        entity_id=req.entity_id,
        title=req.title,
        doc_type=req.doc_type,
        file_path=req.file_path,
        uploaded_by_user_id=req.uploaded_by_user_id,
        is_customer_visible=req.is_customer_visible,
        status="VERIFIED"
    )
    db.add(doc)
    db.commit()
    db.refresh(doc)
    return {"message": "Document registered successfully", "document_id": doc.id}
