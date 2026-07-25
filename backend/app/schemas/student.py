from pydantic import BaseModel, EmailStr
from typing import Optional, List
from datetime import datetime

class SkillBase(BaseModel):
    name: str
    proficiency: str = "intermediate"

class SkillOut(SkillBase):
    id: int
    
    class Config:
        from_attributes = True

class ProjectBase(BaseModel):
    title: str
    description: Optional[str] = None
    url: Optional[str] = None

class ProjectOut(ProjectBase):
    id: int
    
    class Config:
        from_attributes = True

class StudentOut(BaseModel):
    id: int
    user_id: int
    institute_id: int
    department_id: Optional[int] = None
    enrollment_number: str
    roll_number: Optional[str] = None
    branch: Optional[str] = None
    division: Optional[str] = None
    passing_year: Optional[int] = None
    full_name: str
    email: Optional[str] = None
    phone_number: Optional[str] = None
    current_cgpa: float
    course: Optional[str] = None
    semester: Optional[str] = None
    graduation_year: Optional[int] = None
    dob: Optional[str] = None
    gender: Optional[str] = None
    address: Optional[str] = None
    city: Optional[str] = None
    linkedin_url: Optional[str] = None
    github_url: Optional[str] = None
    profile_status: Optional[str] = "pending"
    created_at: datetime
    skills: List[SkillOut] = []
    projects: List[ProjectOut] = []
    
    class Config:
        from_attributes = True

class StudentCreate(BaseModel):
    email: EmailStr
    password: str
    enrollment_number: str
    phone_number: Optional[str] = None
    roll_number: Optional[str] = None
    branch: Optional[str] = None
    division: Optional[str] = None
    passing_year: Optional[int] = None
    full_name: str
    department_name: Optional[str] = None
    current_cgpa: Optional[float] = 0.0
    course: Optional[str] = None
    graduation_year: Optional[int] = None

class StudentUpdate(BaseModel):
    full_name: Optional[str] = None
    email: Optional[EmailStr] = None
    phone_number: Optional[str] = None
    enrollment_number: Optional[str] = None
    roll_number: Optional[str] = None
    branch: Optional[str] = None
    division: Optional[str] = None
    passing_year: Optional[int] = None
    current_cgpa: Optional[float] = None
    course: Optional[str] = None
    semester: Optional[str] = None
    graduation_year: Optional[int] = None
    department_id: Optional[int] = None
    department_name: Optional[str] = None
    dob: Optional[str] = None
    gender: Optional[str] = None
    address: Optional[str] = None
    city: Optional[str] = None
    linkedin_url: Optional[str] = None
    github_url: Optional[str] = None
    password: Optional[str] = None

