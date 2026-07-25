from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from fastapi.staticfiles import StaticFiles
from app.core.config import settings
from app.core.database import Base, engine
import os

# Build database tables dynamically on start
import app.models
Base.metadata.create_all(bind=engine)

def _run_auto_migrations():
    """Applies schema migrations to ensure new security columns exist in database."""
    try:
        from sqlalchemy import text
        with engine.connect() as conn:
            cols = [
                ("failed_login_attempts", "INTEGER DEFAULT 0"),
                ("locked_until", "TIMESTAMP WITH TIME ZONE NULL"),
                ("is_email_verified", "BOOLEAN DEFAULT TRUE"),
                ("email_verification_token_hash", "VARCHAR NULL"),
                ("password_reset_token_hash", "VARCHAR NULL"),
                ("password_reset_expires_at", "TIMESTAMP WITH TIME ZONE NULL"),
                ("password_changed_at", "TIMESTAMP WITH TIME ZONE NULL"),
            ]
            for col_name, col_type in cols:
                try:
                    conn.execute(text(f"ALTER TABLE users ADD COLUMN IF NOT EXISTS {col_name} {col_type};"))
                except Exception:
                    pass
            conn.commit()
    except Exception as e:
        print(f"Auto-migration log: {e}")

_run_auto_migrations()

app = FastAPI(
    title=settings.PROJECT_NAME,
    openapi_url=f"{settings.API_V1_STR}/openapi.json",
    docs_url=f"{settings.API_V1_STR}/docs",
    redoc_url=f"{settings.API_V1_STR}/redoc"
)

# Include OWASP Security Headers Middleware
from app.core.security_headers import OWASPSecurityHeadersMiddleware
app.add_middleware(OWASPSecurityHeadersMiddleware)

# CORS Policy configuration (Must wrap all middleware responses)
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=False,
    allow_methods=["*"],
    allow_headers=["*"],
    expose_headers=["*"],
)

# Mount files server downloads dir
os.makedirs("static/resumes", exist_ok=True)
os.makedirs("static/jd", exist_ok=True)
app.mount("/static", StaticFiles(directory="static"), name="static")

# Include routers
from app.api.auth import router as auth_router
from app.api.student import router as student_router
from app.api.institute import router as institute_router
from app.api.resume import router as resume_router
from app.api.assessment import router as assessment_router
from app.api.analytics import router as analytics_router
from app.api.admin import router as admin_router
from app.api.notifications import router as notifications_router
from app.api.profile import router as profile_router
from app.api.workflows import router as workflow_router
from app.api.verification import router as verification_router
from app.api.career_coach import router as coach_router
from app.api.learning import router as learning_router
from app.api.gamification import router as gamification_router
from app.api.company import router as company_router
from app.api.enterprise_recruiter import router as enterprise_recruiter_router
from app.api.chat import router as chat_router
from app.api.digital_offer import router as digital_offer_router
from app.api.fraud import router as fraud_router
from app.api.search import router as search_router

# Include routers (both with /api/v1 prefix and root fallback)
app.include_router(auth_router, prefix=settings.API_V1_STR)
app.include_router(student_router, prefix=settings.API_V1_STR)
app.include_router(institute_router, prefix=settings.API_V1_STR)
app.include_router(resume_router, prefix=settings.API_V1_STR)
app.include_router(assessment_router, prefix=settings.API_V1_STR)
app.include_router(analytics_router, prefix=settings.API_V1_STR)
app.include_router(admin_router, prefix=settings.API_V1_STR)
app.include_router(notifications_router, prefix=settings.API_V1_STR)
app.include_router(profile_router, prefix=settings.API_V1_STR)
app.include_router(workflow_router, prefix=settings.API_V1_STR)
app.include_router(verification_router, prefix=settings.API_V1_STR)
app.include_router(coach_router, prefix=settings.API_V1_STR)
app.include_router(learning_router, prefix=settings.API_V1_STR)
app.include_router(gamification_router, prefix=settings.API_V1_STR)
app.include_router(company_router, prefix=settings.API_V1_STR)
app.include_router(enterprise_recruiter_router, prefix=settings.API_V1_STR)
app.include_router(chat_router, prefix=settings.API_V1_STR)
app.include_router(digital_offer_router, prefix=settings.API_V1_STR)
app.include_router(fraud_router, prefix=settings.API_V1_STR)
app.include_router(search_router, prefix=settings.API_V1_STR)

# Root level routing fallback for non-prefixed requests
app.include_router(auth_router, include_in_schema=False)
app.include_router(student_router, include_in_schema=False)
app.include_router(institute_router, include_in_schema=False)
app.include_router(resume_router, include_in_schema=False)
app.include_router(assessment_router, include_in_schema=False)
app.include_router(analytics_router, include_in_schema=False)
app.include_router(admin_router, include_in_schema=False)
app.include_router(notifications_router, include_in_schema=False)
app.include_router(profile_router, include_in_schema=False)
app.include_router(workflow_router, include_in_schema=False)
app.include_router(verification_router, include_in_schema=False)
app.include_router(coach_router, include_in_schema=False)
app.include_router(learning_router, include_in_schema=False)
app.include_router(gamification_router, include_in_schema=False)
app.include_router(company_router, include_in_schema=False)
app.include_router(enterprise_recruiter_router, include_in_schema=False)
app.include_router(chat_router, include_in_schema=False)
app.include_router(digital_offer_router, include_in_schema=False)
app.include_router(fraud_router, include_in_schema=False)
app.include_router(search_router, include_in_schema=False)

@app.get("/")
def read_root():
    return {
        "status": "healthy",
        "service": settings.PROJECT_NAME,
        "api_docs_path": f"{settings.API_V1_STR}/docs"
    }
