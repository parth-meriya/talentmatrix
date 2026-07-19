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
    full_name: str
    current_cgpa: float
    created_at: datetime
    skills: List[SkillOut] = []
    projects: List[ProjectOut] = []
    
    class Config:
        from_attributes = True

class StudentCreate(BaseModel):
    email: EmailStr
    password: str
    enrollment_number: str
    full_name: str
    department_name: Optional[str] = None
    current_cgpa: Optional[float] = 0.0

class StudentUpdate(BaseModel):
    full_name: Optional[str] = None
    current_cgpa: Optional[float] = None
