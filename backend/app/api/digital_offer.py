from fastapi import APIRouter, Depends, HTTPException, status, UploadFile, File
from sqlalchemy.orm import Session
from typing import List, Dict, Any, Optional
from datetime import datetime, timezone
import os, uuid

from app.core.database import get_db
from app.auth.auth_bearer import get_current_user, RoleChecker
from app.models.user import User
from app.models.student import Student
from app.models.company import Company, CompanyUser, JobPost, JobApplication
from app.models.enterprise import DigitalOffer
from app.schemas.enterprise_schema import DigitalOfferCreate, DigitalOfferOut
from app.services.automation_engine import automation_engine
from app.services.company_service import require_company_access

router = APIRouter(prefix="/offers", tags=["Digital Offer Acceptance"])


@router.post("/issue", response_model=DigitalOfferOut)
def issue_digital_offer(
    offer_in: DigitalOfferCreate,
    current_user: User = Depends(RoleChecker(["recruiter", "super_admin"])),
    db: Session = Depends(get_db)
):
    _, company = require_company_access(db, current_user, allowed_roles=["company_admin", "hiring_manager"], require_verified=True)
    app = db.query(JobApplication).filter(JobApplication.id == offer_in.application_id).first()
    if not app:
        raise HTTPException(status_code=404, detail="Job application not found.")
    if current_user.role != "super_admin" and (not app.job_post or app.job_post.company_id != company.id):
        raise HTTPException(status_code=403, detail="Access denied: Cannot issue offer for another company's applicant.")

    existing = db.query(DigitalOffer).filter(DigitalOffer.application_id == app.id).first()
    if existing:
        offer = existing
        offer.offer_letter_url = offer_in.offer_letter_url
        offer.salary_offered = offer_in.salary_offered
        offer.joining_date = offer_in.joining_date
        offer.joining_instructions = offer_in.joining_instructions
    else:
        offer = DigitalOffer(
            application_id=app.id,
            student_id=app.student_id,
            job_post_id=app.job_post_id,
            company_id=app.job_post.company_id if app.job_post else 1,
            offer_letter_url=offer_in.offer_letter_url,
            salary_offered=offer_in.salary_offered,
            joining_date=offer_in.joining_date,
            joining_checklist=offer_in.joining_checklist,
            joining_instructions=offer_in.joining_instructions,
            status="pending"
        )
        db.add(offer)

    app.current_stage = "offer"
    db.commit()
    db.refresh(offer)

    st = db.query(Student).filter(Student.id == offer.student_id).first()
    jp = db.query(JobPost).filter(JobPost.id == offer.job_post_id).first()
    comp = db.query(Company).filter(Company.id == offer.company_id).first()

    return DigitalOfferOut(
        id=offer.id,
        application_id=offer.application_id,
        student_id=offer.student_id,
        student_name=st.full_name if st else "Student",
        job_post_id=offer.job_post_id,
        job_title=jp.title if jp else "Role",
        company_name=comp.name if comp else "Company",
        offer_letter_url=offer.offer_letter_url,
        salary_offered=offer.salary_offered,
        joining_date=offer.joining_date,
        status=offer.status,
        rejection_reason=offer.rejection_reason,
        joining_checklist=offer.joining_checklist,
        student_uploaded_docs=offer.student_uploaded_docs,
        joining_instructions=offer.joining_instructions,
        accepted_at=offer.accepted_at,
        created_at=offer.created_at
    )


@router.get("/student", response_model=List[DigitalOfferOut])
def get_student_offers(
    current_user: User = Depends(RoleChecker(["student"])),
    db: Session = Depends(get_db)
):
    st = db.query(Student).filter(Student.user_id == current_user.id).first()
    if not st:
        return []

    offers = db.query(DigitalOffer).filter(DigitalOffer.student_id == st.id).all()
    res = []
    for offer in offers:
        jp = db.query(JobPost).filter(JobPost.id == offer.job_post_id).first()
        comp = db.query(Company).filter(Company.id == offer.company_id).first()
        res.append(DigitalOfferOut(
            id=offer.id,
            application_id=offer.application_id,
            student_id=offer.student_id,
            student_name=st.full_name,
            job_post_id=offer.job_post_id,
            job_title=jp.title if jp else "Role",
            company_name=comp.name if comp else "Company",
            offer_letter_url=offer.offer_letter_url,
            salary_offered=offer.salary_offered,
            joining_date=offer.joining_date,
            status=offer.status,
            rejection_reason=offer.rejection_reason,
            joining_checklist=offer.joining_checklist,
            student_uploaded_docs=offer.student_uploaded_docs,
            joining_instructions=offer.joining_instructions,
            accepted_at=offer.accepted_at,
            created_at=offer.created_at
        ))
    return res


@router.put("/{offer_id}/respond", response_model=DigitalOfferOut)
def respond_to_offer(
    offer_id: int,
    payload: Dict[str, Any],
    current_user: User = Depends(RoleChecker(["student"])),
    db: Session = Depends(get_db)
):
    offer = db.query(DigitalOffer).filter(DigitalOffer.id == offer_id).first()
    if not offer:
        raise HTTPException(status_code=404, detail="Offer not found.")

    action = payload.get("action")  # "accept" or "reject"
    if action == "accept":
        offer.status = "accepted"
        offer.accepted_at = datetime.now(timezone.utc)
        automation_engine.on_offer_accepted(db, offer.id)
    elif action == "reject":
        offer.status = "rejected"
        offer.rejection_reason = payload.get("rejection_reason", "Declined by student")

    db.commit()
    db.refresh(offer)

    st = db.query(Student).filter(Student.id == offer.student_id).first()
    jp = db.query(JobPost).filter(JobPost.id == offer.job_post_id).first()
    comp = db.query(Company).filter(Company.id == offer.company_id).first()

    return DigitalOfferOut(
        id=offer.id,
        application_id=offer.application_id,
        student_id=offer.student_id,
        student_name=st.full_name if st else "Student",
        job_post_id=offer.job_post_id,
        job_title=jp.title if jp else "Role",
        company_name=comp.name if comp else "Company",
        offer_letter_url=offer.offer_letter_url,
        salary_offered=offer.salary_offered,
        joining_date=offer.joining_date,
        status=offer.status,
        rejection_reason=offer.rejection_reason,
        joining_checklist=offer.joining_checklist,
        student_uploaded_docs=offer.student_uploaded_docs,
        joining_instructions=offer.joining_instructions,
        accepted_at=offer.accepted_at,
        created_at=offer.created_at
    )
