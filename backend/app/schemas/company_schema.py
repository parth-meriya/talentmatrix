from pydantic import BaseModel, EmailStr, field_validator
from typing import Optional, List
from datetime import datetime


def _strip_optional(v: Optional[str]) -> Optional[str]:
    if v is None:
        return None
    s = v.strip()
    return s if s else None


# ==========================================
# Company Schemas
# ==========================================

class CompanyCreateRequest(BaseModel):
    name: str
    industry: Optional[str] = None
    website: Optional[str] = None
    headquarters_city: Optional[str] = None
    headquarters_state: Optional[str] = None
    headquarters_country: Optional[str] = "India"
    description: Optional[str] = None
    company_size: Optional[str] = None
    founded_year: Optional[int] = None
    linkedin_url: Optional[str] = None
    contact_email: Optional[EmailStr] = None
    contact_phone: Optional[str] = None


class CompanyUpdateRequest(BaseModel):
    name: Optional[str] = None
    industry: Optional[str] = None
    website: Optional[str] = None
    logo_url: Optional[str] = None
    headquarters_city: Optional[str] = None
    headquarters_state: Optional[str] = None
    headquarters_country: Optional[str] = None
    description: Optional[str] = None
    company_size: Optional[str] = None
    founded_year: Optional[int] = None
    linkedin_url: Optional[str] = None
    contact_email: Optional[EmailStr] = None
    contact_phone: Optional[str] = None

    @field_validator("contact_email", mode="before")
    @classmethod
    def blank_email_to_none(cls, v):
        if isinstance(v, str) and not v.strip():
            return None
        return v


class CompanyResponse(BaseModel):
    id: int
    name: str
    logo_url: Optional[str] = None
    website: Optional[str] = None
    industry: Optional[str] = None
    headquarters_city: Optional[str] = None
    description: Optional[str] = None
    company_size: Optional[str] = None
    contact_email: Optional[str] = None
    contact_phone: Optional[str] = None
    is_verified: bool = False
    verification_status: str = "pending"
    is_active: bool = True

    class Config:
        from_attributes = True


class CompanyVerificationUpdateRequest(BaseModel):
    verification_status: str  # pending, under_review, verified, rejected, suspended
    verification_notes: Optional[str] = None


class CompanyTeamMemberCreate(BaseModel):
    full_name: str
    email: EmailStr
    password: str
    company_role: str = "interviewer"  # company_admin, hiring_manager, interviewer
    designation: Optional[str] = None
    department: Optional[str] = None


class CompanyTeamMemberUpdate(BaseModel):
    company_role: Optional[str] = None
    designation: Optional[str] = None
    department: Optional[str] = None
    is_active: Optional[bool] = None


# ==========================================
# Recruiter Registration
# ==========================================

class RecruiterRegisterRequest(BaseModel):
    full_name: str
    email: EmailStr
    password: str
    company_name: str
    designation: Optional[str] = "HR Manager"
    industry: Optional[str] = None
    company_website: Optional[str] = None


# ==========================================
# Job Post Schemas
# ==========================================

class JobPostCreateRequest(BaseModel):
    title: str
    description: Optional[str] = None
    role_type: Optional[str] = "Full-Time"
    department: Optional[str] = None
    location: Optional[str] = None
    is_remote: Optional[bool] = False
    work_mode: Optional[str] = "onsite"  # remote, hybrid, onsite
    vacancies: Optional[int] = 1
    salary_min: Optional[float] = None
    salary_max: Optional[float] = None
    currency: Optional[str] = "INR"
    stipend_amount: Optional[float] = None
    skills_required: Optional[List[str]] = None
    preferred_skills: Optional[List[str]] = None
    experience_requirements: Optional[str] = None
    education_requirements: Optional[str] = None
    min_cgpa: Optional[float] = 0.0
    min_experience_years: Optional[int] = 0
    eligible_branches: Optional[List[str]] = None
    eligible_passing_years: Optional[List[int]] = None
    application_deadline: Optional[str] = None
    status: Optional[str] = "published"
    is_featured: Optional[bool] = False


class JobPostUpdateRequest(BaseModel):
    title: Optional[str] = None
    description: Optional[str] = None
    role_type: Optional[str] = None
    department: Optional[str] = None
    location: Optional[str] = None
    is_remote: Optional[bool] = None
    work_mode: Optional[str] = None
    vacancies: Optional[int] = None
    salary_min: Optional[float] = None
    salary_max: Optional[float] = None
    currency: Optional[str] = None
    stipend_amount: Optional[float] = None
    skills_required: Optional[List[str]] = None
    preferred_skills: Optional[List[str]] = None
    experience_requirements: Optional[str] = None
    education_requirements: Optional[str] = None
    min_cgpa: Optional[float] = None
    min_experience_years: Optional[int] = None
    eligible_branches: Optional[List[str]] = None
    eligible_passing_years: Optional[List[int]] = None
    application_deadline: Optional[str] = None
    status: Optional[str] = None
    is_featured: Optional[bool] = None


# ==========================================
# Job Application Schemas
# ==========================================

class JobApplicationRequest(BaseModel):
    job_post_id: int
    resume_id: Optional[int] = None
    cover_letter: Optional[str] = None


class ApplicationStageUpdateRequest(BaseModel):
    stage: str  # screening, shortlisted, interview, technical_test, hr_round, offer, hired, rejected
    feedback: Optional[str] = None
    score: Optional[float] = None
    scheduled_at: Optional[str] = None
    rejection_reason: Optional[str] = None


# ==========================================
# AI Candidate Match Schemas
# ==========================================

class AICandidateMatchResponse(BaseModel):
    student_id: int
    student_name: str
    enrollment_number: str
    branch: Optional[str] = None
    cgpa: float = 0.0
    overall_score: float = 0.0
    skill_match_score: float = 0.0
    experience_score: float = 0.0
    education_score: float = 0.0
    resume_quality_score: float = 0.0
    recommendation: Optional[str] = None
    breakdown: Optional[dict] = None


# ==========================================
# Dashboard / Analytics Schemas
# ==========================================

class RecruiterDashboardResponse(BaseModel):
    company_name: str
    total_job_posts: int = 0
    active_job_posts: int = 0
    total_applicants: int = 0
    shortlisted_count: int = 0
    interview_count: int = 0
    offer_count: int = 0
    hired_count: int = 0
    rejected_count: int = 0
    recent_applications: List[dict] = []
    pipeline_summary: dict = {}
