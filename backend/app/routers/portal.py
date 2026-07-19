from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session
from app.core.database import get_db
from app.models.client import Client
from app.models.proposal import Proposal
from app.models.business import Business
from app.models.audit import AuditReport
from app.models.crm import CRMNote
from pydantic import BaseModel
from typing import Optional, Dict, Any

router = APIRouter(prefix="/portal", tags=["Client Portal"])

class PortalNoteRequest(BaseModel):
    content: str

@router.get("/info/{token}")
def get_portal_info(token: str, db: Session = Depends(get_db)):
    """
    Publicly accessible endpoint that uses the secure UUID token to fetch client dashboard info.
    """
    client = db.query(Client).filter(Client.portal_token == token).first()
    if not client:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Portal access link is invalid or expired."
        )

    # Fetch associated proposals, business profile, and audit scores
    proposal = db.query(Proposal).filter(Proposal.client_id == client.id).order_by(Proposal.created_at.desc()).first()
    
    business_data = None
    audit_data = None
    proposal_data = None

    if proposal:
        # Map proposal
        proposal_data = {
            "id": proposal.id,
            "title": proposal.title,
            "summary": proposal.summary,
            "website_scope": proposal.website_scope,
            "timeline": proposal.timeline,
            "pricing": proposal.pricing,
            "deliverables": proposal.deliverables,
            "technology_stack": proposal.technology_stack,
            "maintenance_plan": proposal.maintenance_plan,
            "status": proposal.status,
            "pdf_url": proposal.pdf_url
        }

        # Map business
        business = db.query(Business).filter(Business.id == proposal.business_id).first()
        if business:
            business_data = {
                "id": business.id,
                "name": business.name,
                "category": business.category,
                "website": business.website,
                "logo_url": business.logo_url
            }

            # Map audit report
            audit = db.query(AuditReport).filter(AuditReport.business_id == business.id).first()
            if audit:
                audit_data = {
                    "website_score": audit.website_score,
                    "seo_score": audit.seo_score,
                    "brand_score": audit.brand_score,
                    "trust_score": audit.trust_score,
                    "performance_score": audit.performance_score,
                    "mobile_score": audit.mobile_score,
                    "security_score": audit.security_score,
                    "overall_score": audit.overall_score,
                    "website_recommendation": audit.website_recommendation,
                    "suggested_features": audit.suggested_features
                }

    # Fetch CRM Notes
    notes = db.query(CRMNote).filter(CRMNote.client_id == client.id).order_by(CRMNote.created_at.desc()).all()
    serialized_notes = [{
        "id": n.id,
        "note_type": n.note_type,
        "content": n.content,
        "created_at": n.created_at
    } for n in notes]

    return {
        "client": {
            "id": client.id,
            "name": client.name,
            "company": client.company,
            "status": client.status
        },
        "business": business_data,
        "audit": audit_data,
        "proposal": proposal_data,
        "notes": serialized_notes
    }

@router.post("/note/{token}")
def post_portal_note(token: str, req: PortalNoteRequest, db: Session = Depends(get_db)):
    """
    Allows a client to submit feedback notes directly from their portal into the CRM logs.
    """
    client = db.query(Client).filter(Client.portal_token == token).first()
    if not client:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Portal access link is invalid or expired."
        )

    # Save as CRM Note
    db_note = CRMNote(
        client_id=client.id,
        note_type="meeting_note",
        content=f"Client Feedback: {req.content}",
        status="completed"
    )
    db.add(db_note)
    db.commit()
    db.refresh(db_note)

    return {
        "id": db_note.id,
        "note_type": db_note.note_type,
        "content": db_note.content,
        "created_at": db_note.created_at
    }
