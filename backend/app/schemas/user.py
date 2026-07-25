from pydantic import BaseModel, EmailStr
from typing import Optional

class LoginRequest(BaseModel):
    email: Optional[EmailStr] = None
    enrollment_number: Optional[str] = None
    password: str

class TokenResponse(BaseModel):
    access_token: str
    refresh_token: str
    token_type: str = "bearer"
    role: str
    user_id: int
    email: str

class TokenRefreshRequest(BaseModel):
    refresh_token: str

class StudentRegisterRequest(BaseModel):
    full_name: str
    email: EmailStr
    password: str
    enrollment_number: str
    institute_code: str
    phone_number: Optional[str] = None
    roll_number: Optional[str] = None
    branch: Optional[str] = None
    division: Optional[str] = None
    passing_year: Optional[int] = None
    current_cgpa: Optional[float] = 0.0
