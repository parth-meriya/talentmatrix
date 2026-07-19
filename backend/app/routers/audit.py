import os
import shutil
import uuid
from fastapi import APIRouter, Depends, HTTPException, UploadFile, File, Form, status
from sqlalchemy.orm import Session
from app.core.database import get_db
from app.auth.auth_handler import get_current_user
from app.models.user import User
from app.models.business import Business
from app.models.audit import AuditReport
from app.schemas.audit import BusinessOut, AuditReportOut, FullAuditResponse
from app.services.analysis_service import analysis_service
from app.services.prompt_service import prompt_service
from typing import Optional, List

router = APIRouter(prefix="/audit", tags=["Business Audit"])

# Ensure directory for uploads
UPLOAD_DIR = "static/logos"
os.makedirs(UPLOAD_DIR, exist_ok=True)

@router.post("/create", response_model=BusinessOut)
async def create_business(
    name: str = Form(...),
    category: Optional[str] = Form(None),
    address: Optional[str] = Form(None),
    phone: Optional[str] = Form(None),
    website: Optional[str] = Form(None),
    google_maps_url: Optional[str] = Form(None),
    additional_notes: Optional[str] = Form(None),
    logo: Optional[UploadFile] = File(None),
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    # Billing constraint: Free users can only audit/create up to 3 businesses
    if current_user.role == "user":
        business_count = db.query(Business).filter(Business.user_id == current_user.id).count()
        if business_count >= 3:
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail="Subscription limit reached. Free plans are restricted to 3 business audits. Please upgrade to Pro/Agency."
            )

    # 1. Handle logo upload
    logo_url = None
    if logo:
        file_ext = os.path.splitext(logo.filename)[1].lower()
        allowed_extensions = {".png", ".jpg", ".jpeg", ".webp", ".svg", ".gif"}
        if file_ext not in allowed_extensions:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="Invalid file type. Only PNG, JPG, JPEG, WEBP, SVG, and GIF are allowed."
            )
        if not logo.content_type or not logo.content_type.startswith("image/"):
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="Invalid file content. Must be an image file."
            )

        unique_filename = f"{uuid.uuid4().hex}{file_ext}"
        filepath = os.path.join(UPLOAD_DIR, unique_filename)
        
        with open(filepath, "wb") as buffer:
            shutil.copyfileobj(logo.file, buffer)
        logo_url = f"/static/logos/{unique_filename}"

    # 2. Gather default scraped info
    scraped_info = analysis_service.scrape_business_info(
        name=name,
        maps_url=google_maps_url,
        website_url=website
    )

    # Calculate default opportunity score (e.g. higher score if rating is low or website is missing)
    opp_score = 30.0
    if not website:
        opp_score += 40.0
    if scraped_info.get("google_rating", 5.0) < 4.0:
        opp_score += 30.0

    # 3. Create Business entry
    db_business = Business(
        user_id=current_user.id,
        name=name,
        category=category or scraped_info["category"],
        address=address or scraped_info["address"],
        phone=phone or scraped_info["phone"],
        website=website or scraped_info["website"],
        google_rating=scraped_info["google_rating"],
        review_count=scraped_info["review_count"],
        working_hours=scraped_info["working_hours"],
        photos=scraped_info["photos"],
        location_lat=scraped_info["location_lat"],
        location_lng=scraped_info["location_lng"],
        description=additional_notes or scraped_info["description"],
        services=scraped_info["services"],
        logo_url=logo_url,
        opportunity_score=opp_score,
        status="pending"
    )

    db.add(db_business)
    db.commit()
    db.refresh(db_business)
    return db_business


@router.post("/run/{business_id}", response_model=FullAuditResponse)
def run_audit(
    business_id: int,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    """
    Triggers the AI audit analysis and generates the structured scorecards,
    strategy reports, and the Cursor/Antigravity developer prompts.
    """
    business = db.query(Business).filter(
        Business.id == business_id, 
        Business.user_id == current_user.id
    ).first()

    if not business:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Business not found or access denied."
        )

    # Invalidate cache
    from app.services.cache_service import cache_service
    cache_service.delete(db, f"audit_report_{business_id}")

    # Check if a running/queued job already exists for this business
    from app.models.job import Job
    active_jobs = db.query(Job).filter(
        Job.task_name == "run_audit",
        Job.status.in_(["queued", "running"])
    ).all()
    
    matching_job = next((j for j in active_jobs if j.payload and j.payload.get("business_id") == business_id), None)
    if matching_job:
        return {"business": business, "job": matching_job}

    # Queue the background job
    job = Job(
        task_name="run_audit",
        payload={"business_id": business_id},
        user_id=current_user.id,
        status="queued"
    )
    business.status = "queued"
    
    db.add(job)
    db.commit()
    db.refresh(job)
    db.refresh(business)

    from app.models.audit import AuditReport
    existing_report = db.query(AuditReport).filter(AuditReport.business_id == business_id).first()

    return {"business": business, "audit": existing_report, "job": job}


@router.get("/list", response_model=List[BusinessOut])
def list_businesses(
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    """
    Returns all businesses registered by the user.
    """
    return db.query(Business).filter(Business.user_id == current_user.id).order_by(Business.created_at.desc()).all()


@router.get("/report/{business_id}", response_model=FullAuditResponse)
def get_report(
    business_id: int,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    """
    Fetches the completed audit report for a business, leveraging cache.
    """
    business = db.query(Business).filter(
        Business.id == business_id,
        Business.user_id == current_user.id
    ).first()

    if not business:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Business not found."
        )

    # Check cache first
    from app.services.cache_service import cache_service
    cache_key = f"audit_report_{business_id}"
    cached_result = cache_service.get(db, cache_key)
    if cached_result is not None:
        return cached_result

    audit = db.query(AuditReport).filter(AuditReport.business_id == business.id).first()
    
    # Serialize response to ensure clean JSON caching
    serialized_response = {
        "business": {
            "id": business.id,
            "user_id": business.user_id,
            "name": business.name,
            "category": business.category,
            "address": business.address,
            "phone": business.phone,
            "website": business.website,
            "logo_url": business.logo_url,
            "google_rating": business.google_rating,
            "review_count": business.review_count,
            "opportunity_score": business.opportunity_score,
            "status": business.status,
            "created_at": business.created_at.isoformat() if business.created_at else None
        },
        "audit": {
            "id": audit.id,
            "business_id": audit.business_id,
            "website_score": audit.website_score,
            "seo_score": audit.seo_score,
            "brand_score": audit.brand_score,
            "trust_score": audit.trust_score,
            "performance_score": audit.performance_score,
            "mobile_score": audit.mobile_score,
            "security_score": audit.security_score,
            "overall_score": audit.overall_score,
            "website_recommendation": audit.website_recommendation,
            "suggested_features": audit.suggested_features,
            "seo_strategy": audit.seo_strategy,
            "branding_suggestions": audit.branding_suggestions,
            "website_blueprint": audit.website_blueprint,
            "security_checklist": audit.security_checklist,
            "ai_prompt": audit.ai_prompt,
            "created_at": audit.created_at.isoformat() if audit.created_at else None
        } if audit else None
    }

    # Set cache (1 hour TTL)
    cache_service.set(db, cache_key, serialized_response, ttl_seconds=3600)
    
    return serialized_response
