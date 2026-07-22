from pydantic import BaseModel, EmailStr, Field
from typing import Optional, List, Dict, Any
from datetime import datetime

class SkillInput(BaseModel):
    name: str
    proficiency: Optional[str] = "intermediate"

class ProjectInput(BaseModel):
    title: str
    description: Optional[str] = None
    url: Optional[str] = None

class ProfileUpdateRequest(BaseModel):
    full_name: Optional[str] = None
    username: Optional[str] = None
    phone: Optional[str] = None
    dob: Optional[str] = None
    gender: Optional[str] = None
    address: Optional[str] = None
    city: Optional[str] = None
    state: Optional[str] = None
    country: Optional[str] = None
    
    # Student specific
    enrollment_number: Optional[str] = None
    student_id_number: Optional[str] = None
    course: Optional[str] = None
    semester: Optional[str] = None
    graduation_year: Optional[int] = None
    current_cgpa: Optional[float] = None
    linkedin_url: Optional[str] = None
    github_url: Optional[str] = None
    portfolio_url: Optional[str] = None
    skills: Optional[List[SkillInput]] = None
    projects: Optional[List[ProjectInput]] = None

    # Institute Admin specific
    employee_id: Optional[str] = None
    designation: Optional[str] = None
    office_address: Optional[str] = None
    institute_name: Optional[str] = None
    institute_code: Optional[str] = None
    institute_website: Optional[str] = None

class PasswordChangeRequest(BaseModel):
    current_password: str
    new_password: str = Field(min_length=6, description="Password must be at least 6 characters")

class AccountDeleteRequest(BaseModel):
    confirmation_password: str

class NotificationPreferencesRequest(BaseModel):
    email_notifications: bool = True
    sms_notifications: bool = False
    system_alerts: bool = True
    weekly_digest: bool = True

class ProfileResponse(BaseModel):
    user_id: int
    email: str
    username: Optional[str] = None
    role: str
    full_name: str
    phone: Optional[str] = None
    avatar_url: Optional[str] = None
    cover_url: Optional[str] = None
    is_active: bool = True
    two_factor_enabled: bool = False
    created_at: str
    last_login: Optional[str] = None
    notification_preferences: Optional[Dict[str, Any]] = None
    
    # Role payload
    role_details: Dict[str, Any] = {}
    statistics: Dict[str, Any] = {}
    permissions: List[str] = []

class ActivityLogItem(BaseModel):
    id: int
    action: str
    details: Optional[str] = None
    timestamp: str

class SecurityOverviewResponse(BaseModel):
    two_factor_enabled: bool
    last_login: Optional[str] = None
    account_created: str
    active_sessions_count: int = 1
    api_key_status: str = "Active"

class StatisticsResponse(BaseModel):
    metrics: Dict[str, Any]
