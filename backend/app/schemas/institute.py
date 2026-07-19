from pydantic import BaseModel, EmailStr
from typing import Optional
from datetime import datetime

class InstituteOut(BaseModel):
    id: int
    name: str
    domain: Optional[str] = None
    address: Optional[str] = None
    subscription_status: str
    created_at: datetime
    
    class Config:
        from_attributes = True

class InstituteCreate(BaseModel):
    name: str
    domain: Optional[str] = None
    address: Optional[str] = None
    admin_email: EmailStr
    admin_password: str
    admin_name: str

class InstituteAdminOut(BaseModel):
    id: int
    user_id: int
    institute_id: int
    full_name: str
    created_at: datetime
    
    class Config:
        from_attributes = True
