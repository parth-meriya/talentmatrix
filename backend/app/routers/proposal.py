import os
from fastapi import APIRouter, Depends, HTTPException, status
from fastapi.responses import FileResponse
from sqlalchemy.orm import Session
from app.core.database import get_db
from app.auth.auth_handler import get_current_user
from app.models.user import User
from app.models.client import Client
from app.models.business import Business
from app.models.proposal import Proposal
from app.schemas.proposal import ProposalOut, ProposalCreate, ProposalUpdate, ProposalGenerateRequest
from app.services.proposal_service import proposal_service
from typing import List

router = APIRouter(prefix="/proposals", tags=["Proposal Generator"])

PDF_DIR = "static/proposals"
os.makedirs(PDF_DIR, exist_ok=True)

from app.schemas.job import JobOut

@router.post("/generate", response_model=JobOut)
def generate_proposal(
    req: ProposalGenerateRequest,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    """
    Assembles client & business data, queues the AI proposal generation as a background job,
    and returns the tracking job.
    """
    # Billing constraint: Free users cannot generate proposals
    if current_user.role == "user":
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Feature restricted. AI Proposal generation is only available on Pro/Agency plans. Please upgrade."
        )

    # 1. Verify Client and Business exist and belong to the user
    client = db.query(Client).filter(Client.id == req.client_id, Client.user_id == current_user.id).first()
    business = db.query(Business).filter(Business.id == req.business_id, Business.user_id == current_user.id).first()
    
    if not client or not business:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Client or Business profile not found."
        )

    # 2. Check if a duplicate active job is already running
    from app.models.job import Job
    active_jobs = db.query(Job).filter(
        Job.task_name == "generate_proposal",
        Job.status.in_(["queued", "running"])
    ).all()

    matching_job = next((
        j for j in active_jobs 
        if j.payload and j.payload.get("client_id") == req.client_id and j.payload.get("business_id") == req.business_id
    ), None)

    if matching_job:
        return matching_job

    # 3. Create and queue job
    job = Job(
        task_name="generate_proposal",
        payload={
            "client_id": req.client_id,
            "business_id": req.business_id,
            "notes": req.notes,
            "custom_pricing_total": req.custom_pricing_total
        },
        user_id=current_user.id,
        status="queued"
    )

    db.add(job)
    db.commit()
    db.refresh(job)

    return job


@router.get("/list", response_model=List[ProposalOut])
def list_proposals(
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    """
    Lists all generated proposals for the user.
    """
    return db.query(Proposal).join(Client).filter(Client.user_id == current_user.id).order_by(Proposal.created_at.desc()).all()


@router.get("/{proposal_id}", response_model=ProposalOut)
def get_proposal(
    proposal_id: int,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    """
    Retrieves proposal specifics.
    """
    proposal = db.query(Proposal).join(Client).filter(
        Proposal.id == proposal_id,
        Client.user_id == current_user.id
    ).first()

    if not proposal:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Proposal not found."
        )
    return proposal


@router.put("/{proposal_id}", response_model=ProposalOut)
def update_proposal(
    proposal_id: int,
    proposal_in: ProposalUpdate,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    """
    Updates parameters like proposal status or scope, and regenerates the PDF.
    """
    proposal = db.query(Proposal).join(Client).filter(
        Proposal.id == proposal_id,
        Client.user_id == current_user.id
    ).first()

    if not proposal:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Proposal not found."
        )

    for field, value in proposal_in.model_dump(exclude_unset=True).items():
        setattr(proposal, field, value)
        
    db.commit()
    db.refresh(proposal)

    # Regenerate PDF to match updates
    pdf_filename = f"proposal_{proposal.id}.pdf"
    pdf_path = os.path.join(PDF_DIR, pdf_filename)
    proposal_service.create_pdf(proposal, pdf_path)

    return proposal


@router.get("/{proposal_id}/download-pdf")
def download_proposal_pdf(
    proposal_id: int,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    """
    Serves the binary PDF file stream for direct browser downloads.
    """
    proposal = db.query(Proposal).join(Client).filter(
        Proposal.id == proposal_id,
        Client.user_id == current_user.id
    ).first()

    if not proposal:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Proposal not found."
        )

    pdf_filename = f"proposal_{proposal.id}.pdf"
    pdf_path = os.path.join(PDF_DIR, pdf_filename)

    if not os.path.exists(pdf_path):
        # Regenerate if missing
        proposal_service.create_pdf(proposal, pdf_path)

    return FileResponse(
        pdf_path, 
        media_type="application/pdf", 
        filename=f"GrowthAudit_Proposal_{proposal.id}.pdf"
    )
