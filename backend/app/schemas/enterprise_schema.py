from pydantic import BaseModel, Field
from typing import List, Dict, Any, Optional
from datetime import datetime


class CompanyDocumentCreate(BaseModel):
    title: str
    document_type: str  # Offer Template, Hiring Policy, Internship Letter, NDA, Training Document, Company Brochure, JD Template
    file_url: str
    version: Optional[str] = "v1.0"
    file_size_bytes: Optional[int] = 0


class CompanyDocumentOut(BaseModel):
    id: int
    company_id: int
    title: str
    document_type: str
    file_url: str
    version: str
    file_size_bytes: int
    is_secured: bool
    created_at: datetime

    class Config:
        from_attributes = True


class TalentPoolCreate(BaseModel):
    name: str
    description: Optional[str] = None
    tags: Optional[List[str]] = []


class TalentPoolOut(BaseModel):
    id: int
    company_id: int
    name: str
    description: Optional[str]
    tags: Optional[List[str]]
    candidate_count: Optional[int] = 0
    created_at: datetime

    class Config:
        from_attributes = True


class InterviewFeedbackCreate(BaseModel):
    application_id: int
    technical_rating: float = 5.0
    communication_rating: float = 5.0
    problem_solving_rating: float = 5.0
    confidence_rating: float = 5.0
    coding_rating: float = 5.0
    behaviour_rating: float = 5.0
    overall_recommendation: str = "Hire"  # Strong Hire, Hire, Hold, Reject
    comments: Optional[str] = None


class InterviewFeedbackOut(BaseModel):
    id: int
    application_id: int
    interviewer_name: Optional[str] = "Recruiter"
    technical_rating: float
    communication_rating: float
    problem_solving_rating: float
    confidence_rating: float
    coding_rating: float
    behaviour_rating: float
    overall_recommendation: str
    comments: Optional[str]
    ai_summary: Optional[str]
    created_at: datetime

    class Config:
        from_attributes = True


class RecruitmentEventCreate(BaseModel):
    title: str
    event_type: str = "Interview"  # Interview, Campus Drive, Deadline, Offer Expiry, Event
    start_time: datetime
    end_time: datetime
    location_or_link: Optional[str] = None
    description: Optional[str] = None
    student_ids: Optional[List[int]] = []


class RecruitmentEventOut(BaseModel):
    id: int
    company_id: int
    title: str
    event_type: str
    start_time: datetime
    end_time: datetime
    location_or_link: Optional[str]
    description: Optional[str]
    student_ids: Optional[List[int]]
    created_at: datetime

    class Config:
        from_attributes = True


class ChatMessageCreate(BaseModel):
    receiver_user_id: int
    message_text: str
    attachment_url: Optional[str] = None
    attachment_type: Optional[str] = None


class ChatMessageOut(BaseModel):
    id: int
    sender_user_id: int
    sender_name: Optional[str]
    receiver_user_id: int
    receiver_name: Optional[str]
    message_text: str
    attachment_url: Optional[str]
    attachment_type: Optional[str]
    is_read: bool
    created_at: datetime

    class Config:
        from_attributes = True


class DigitalOfferCreate(BaseModel):
    application_id: int
    offer_letter_url: str
    salary_offered: float  # LPA
    joining_date: Optional[datetime] = None
    joining_instructions: Optional[str] = None
    joining_checklist: Optional[List[Dict[str, Any]]] = [
        {"task": "Upload Aadhaar / Govt ID", "completed": False},
        {"task": "Sign Offer Letter Copy", "completed": False},
        {"task": "Submit Degree / Marksheets", "completed": False}
    ]


class DigitalOfferOut(BaseModel):
    id: int
    application_id: int
    student_id: int
    student_name: Optional[str]
    job_post_id: int
    job_title: Optional[str]
    company_name: Optional[str]
    offer_letter_url: str
    salary_offered: float
    joining_date: Optional[datetime]
    status: str
    rejection_reason: Optional[str]
    joining_checklist: Optional[List[Dict[str, Any]]]
    student_uploaded_docs: Optional[List[Dict[str, Any]]]
    joining_instructions: Optional[str]
    accepted_at: Optional[datetime]
    created_at: datetime

    class Config:
        from_attributes = True


class CandidateCompareRequest(BaseModel):
    student_ids: List[int]
    job_post_id: Optional[int] = None


class CandidateCompareItem(BaseModel):
    student_id: int
    full_name: str
    enrollment_number: str
    branch: str
    cgpa: float
    resume_score: float
    verification_score: float
    assessment_score: float
    projects_count: int
    certificates_count: int
    learning_progress_pct: float
    placement_readiness: str
    interview_rating_avg: float
    top_skills: List[str]
    weak_skills: List[str]
    key_strengths: List[str]
    ai_recommendation: str
    recommendation_score: float  # 0-100


class CandidateCompareResponse(BaseModel):
    compared_candidates: List[CandidateCompareItem]
    best_fit_student_id: int
    best_fit_name: str
    ai_comparative_summary: str


class FraudRiskLogOut(BaseModel):
    id: int
    student_id: int
    student_name: Optional[str]
    enrollment_number: Optional[str]
    risk_score: float
    risk_level: str
    flagged_reasons: Optional[List[str]]
    details: Optional[Dict[str, Any]]
    is_resolved: bool
    resolution_notes: Optional[str]
    created_at: datetime

    class Config:
        from_attributes = True


class SystemAuditLogOut(BaseModel):
    id: int
    user_id: Optional[int]
    user_email: Optional[str]
    user_role: Optional[str]
    action: str
    resource_type: Optional[str]
    resource_id: Optional[int]
    old_value: Optional[Dict[str, Any]]
    new_value: Optional[Dict[str, Any]]
    ip_address: Optional[str]
    user_agent: Optional[str]
    device_info: Optional[str]
    timestamp: datetime

    class Config:
        from_attributes = True
