from pydantic import BaseModel, EmailStr
from typing import Optional
from datetime import datetime

class InstituteOut(BaseModel):
    id: int
    name: str
    code: Optional[str] = None
    domain: Optional[str] = None
    website: Optional[str] = None
    address: Optional[str] = None
    city: Optional[str] = None
    state: Optional[str] = None
    country: Optional[str] = None
    logo_url: Optional[str] = None
    subscription_status: str
    is_active: bool = True
    admin_name: Optional[str] = None
    admin_email: Optional[str] = None
    admin_phone: Optional[str] = None
    created_at: datetime
    
    class Config:
        from_attributes = True

class InstituteCreate(BaseModel):
    name: str
    code: Optional[str] = None
    domain: Optional[str] = None
    website: Optional[str] = None
    address: Optional[str] = None
    city: Optional[str] = None
    state: Optional[str] = None
    country: Optional[str] = None
    admin_email: EmailStr
    admin_password: str
    admin_name: str
    admin_phone: Optional[str] = None

class InstituteUpdate(BaseModel):
    name: Optional[str] = None
    code: Optional[str] = None
    domain: Optional[str] = None
    website: Optional[str] = None
    address: Optional[str] = None
    city: Optional[str] = None
    state: Optional[str] = None
    country: Optional[str] = None
    subscription_status: Optional[str] = None
    admin_name: Optional[str] = None
    admin_email: Optional[EmailStr] = None
    admin_phone: Optional[str] = None
    admin_password: Optional[str] = None

class InstituteAdminOut(BaseModel):
    id: int
    user_id: int
    institute_id: int
    full_name: str
    created_at: datetime
    
    class Config:
        from_attributes = True
