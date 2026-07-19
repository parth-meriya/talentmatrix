from pydantic import BaseModel
from typing import Optional, Dict, Any, List
from datetime import datetime

class LeadBase(BaseModel):
    name: str
    category: Optional[str] = None
    address: Optional[str] = None
    rating: Optional[float] = 0.0
    rating_count: Optional[int] = 0
    website_available: Optional[bool] = False
    opportunity_score: Optional[float] = 0.0
    phone: Optional[str] = None
    contact_info: Optional[Dict[str, Any]] = None

class LeadCreate(LeadBase):
    pass

class LeadUpdate(BaseModel):
    status: Optional[str] = None
    opportunity_score: Optional[float] = None

class LeadOut(LeadBase):
    id: int
    user_id: int
    status: str
    created_at: datetime

    class Config:
        from_attributes = True

class LeadSearchRequest(BaseModel):
    city: str
    category: str
    radius: Optional[float] = 5000.0  # in meters
    min_rating: Optional[float] = 0.0
    website_status: Optional[str] = "all"  # all, yes, no
