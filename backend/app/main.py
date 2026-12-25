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
    """Applies portable schema migrations across PostgreSQL and SQLite."""
    try:
        from sqlalchemy import inspect, text
        inspector = inspect(engine)
        table_names = set(inspector.get_table_names())

        def ensure_columns(table: str, cols: list):
            if table not in table_names:
                return
            existing = {c["name"] for c in inspector.get_columns(table)}
            with engine.connect() as conn:
                for col_name, col_type in cols:
                    if col_name not in existing:
                        try:
                            conn.execute(text(f"ALTER TABLE {table} ADD COLUMN {col_name} {col_type};"))
                        except Exception as col_err:
                            print(f"Auto-migration skip {table}.{col_name}: {col_err}")
                conn.commit()

        ensure_columns("users", [
            ("failed_login_attempts", "INTEGER DEFAULT 0"),
            ("locked_until", "TIMESTAMP NULL"),
            ("is_email_verified", "BOOLEAN DEFAULT TRUE"),
            ("email_verification_token_hash", "VARCHAR NULL"),
            ("password_reset_token_hash", "VARCHAR NULL"),
            ("password_reset_expires_at", "TIMESTAMP NULL"),
            ("password_changed_at", "TIMESTAMP NULL"),
        ])
        ensure_columns("companies", [
            ("contact_email", "VARCHAR NULL"),
            ("contact_phone", "VARCHAR NULL"),
            ("verification_status", "VARCHAR DEFAULT 'pending'"),
            ("verification_notes", "TEXT NULL"),
            ("verified_at", "TIMESTAMP NULL"),
            ("verified_by_user_id", "INTEGER NULL"),
        ])
        ensure_columns("company_users", [
            ("company_role", "VARCHAR DEFAULT 'company_admin'"),
            ("is_active", "BOOLEAN DEFAULT TRUE"),
        ])
        ensure_columns("job_posts", [
            ("preferred_skills", "JSON NULL"),
            ("experience_requirements", "TEXT NULL"),
            ("education_requirements", "TEXT NULL"),
            ("work_mode", "VARCHAR DEFAULT 'onsite'"),
            ("vacancies", "INTEGER DEFAULT 1"),
        ])

        with engine.connect() as conn:
            try:
                conn.execute(text("UPDATE companies SET verification_status = 'verified' WHERE is_verified = TRUE AND (verification_status IS NULL OR verification_status = 'pending');"))
                conn.execute(text("UPDATE companies SET verification_status = 'pending' WHERE verification_status IS NULL;"))
                conn.execute(text("UPDATE company_users SET company_role = 'company_admin' WHERE company_role IS NULL;"))
                conn.execute(text("UPDATE company_users SET is_active = TRUE WHERE is_active IS NULL;"))
                conn.commit()
            except Exception:
                pass
    except Exception as e:
        print(f"Auto-migration log: {e}")

_run_auto_migrations()

def _seed_initial_data():
    """Seeds default admin, institute, and student accounts if database is empty."""
    try:
        from app.database.connection import SessionLocal
        from app.models.user import User
        from app.models.institute import Institute, InstituteAdmin
        from app.models.student import Student, Department
        from app.auth.security import hash_password

        db = SessionLocal()
        try:
            admin_user = db.query(User).filter(User.role == "super_admin").first()
            if not admin_user:
                # 1. Super Admin
                super_admin = User(
                    email="admin@talentmatrix.com",
                    password_hash=hash_password("password123"),
                    role="super_admin"
                )
                db.add(super_admin)

                # 2. Institute & Admin
                inst = db.query(Institute).filter(Institute.name == "Institute of Technology").first()
                if not inst:
                    inst = Institute(name="Institute of Technology", domain="technology.edu", address="100 Innovation Way", code="TECH-01")
                    db.add(inst)
                    db.commit()
                    db.refresh(inst)

                inst_user = db.query(User).filter(User.email == "inst_admin@technology.edu").first()
                if not inst_user:
                    inst_user = User(
                        email="inst_admin@technology.edu",
                        password_hash=hash_password("password123"),
                        role="institute_admin"
                    )
                    db.add(inst_user)
                    db.commit()
                    db.refresh(inst_user)

                    admin_profile = InstituteAdmin(
                        user_id=inst_user.id,
                        institute_id=inst.id,
                        full_name="Dr. Richard Feynman",
                        designation="Dean of Academic Affairs",
                        employee_id="EMP-1001"
                    )
                    db.add(admin_profile)

                # 3. Department
                dept = db.query(Department).filter(Department.institute_id == inst.id).first()
                if not dept:
                    dept = Department(institute_id=inst.id, name="Computer Science & Engineering")
                    db.add(dept)
                    db.commit()
                    db.refresh(dept)

                # 4. Student Candidate
                student_user = db.query(User).filter(User.email == "student1@technology.edu").first()
                if not student_user:
                    student_user = User(
                        email="student1@technology.edu",
                        password_hash=hash_password("password123"),
                        role="student"
                    )
                    db.add(student_user)
                    db.commit()
                    db.refresh(student_user)

                    student = Student(
                        user_id=student_user.id,
                        institute_id=inst.id,
                        department_id=dept.id,
                        enrollment_number="EN101",
                        student_id_number="STU-2026-01",
                        full_name="Albert Einstein",
                        current_cgpa=8.9,
                        course="B.Tech Computer Science",
                        semester="6th Semester",
                        graduation_year=2026,
                        profile_status="approved",
                        is_active=True
                    )
                    db.add(student)

                db.commit()
                print("Initial seed data populated successfully!")

            # Ensure demo recruiter exists for demo logins
            rec_user = db.query(User).filter(User.email == "recruiter@techcorp.com").first()
            if not rec_user:
                from app.models.company import Company, CompanyUser

                company = db.query(Company).filter(Company.name == "TechCorp Innovations").first()
                if not company:
                    company = Company(
                        name="TechCorp Innovations",
                        industry="Software & AI",
                        website="https://techcorp.example.com",
                        headquarters_city="Bengaluru",
                        headquarters_country="India",
                        company_size="201-500",
                        contact_email="hr@techcorp.example.com",
                        is_verified=True,
                        verification_status="verified",
                        is_active=True
                    )
                    db.add(company)
                    db.commit()
                    db.refresh(company)

                rec_user = User(
                    email="recruiter@techcorp.com",
                    username="TechCorp Recruiter",
                    password_hash=hash_password("password123"),
                    role="recruiter",
                    is_active=True
                )
                db.add(rec_user)
                db.commit()
                db.refresh(rec_user)

                db.add(CompanyUser(
                    user_id=rec_user.id,
                    company_id=company.id,
                    company_role="company_admin",
                    designation="Talent Acquisition Lead",
                    department="Engineering Hiring",
                    is_primary_contact=True,
                    is_active=True
                ))
                db.commit()
                print("Demo recruiter seeded successfully!")
        except Exception as seed_err:
            print(f"Seed data log: {seed_err}")
            db.rollback()
        finally:
            db.close()
    except Exception as e:
        print(f"Auto-seed exception: {e}")

_seed_initial_data()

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
os.makedirs("static/logos", exist_ok=True)
os.makedirs("static/documents", exist_ok=True)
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
