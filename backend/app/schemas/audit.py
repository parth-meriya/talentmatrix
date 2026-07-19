from pydantic import BaseModel, HttpUrl
from typing import Optional, List, Dict, Any
from datetime import datetime

class BusinessBase(BaseModel):
    name: str
    category: Optional[str] = None
    address: Optional[str] = None
    phone: Optional[str] = None
    website: Optional[str] = None
    logo_url: Optional[str] = None

class BusinessCreate(BusinessBase):
    google_maps_url: Optional[str] = None
    additional_notes: Optional[str] = None

class BusinessOut(BusinessBase):
    id: int
    user_id: int
    google_rating: float
    review_count: int
    working_hours: Optional[Dict[str, Any]] = None
    photos: Optional[List[str]] = None
    location_lat: Optional[float] = None
    location_lng: Optional[float] = None
    description: Optional[str] = None
    services: Optional[List[str]] = None
    opportunity_score: float
    status: str
    created_at: datetime

    class Config:
        from_attributes = True

# Audit Schemas
class AuditReportCreate(BaseModel):
    business_id: int

class AuditReportOut(BaseModel):
    id: int
    business_id: int
    website_score: float
    seo_score: float
    brand_score: float
    trust_score: float
    performance_score: float
    mobile_score: float
    security_score: float
    overall_score: float
    
    website_recommendation: Optional[Dict[str, Any]] = None
    suggested_features: Optional[Dict[str, Any]] = None
    seo_strategy: Optional[Dict[str, Any]] = None
    branding_suggestions: Optional[Dict[str, Any]] = None
    website_blueprint: Optional[Dict[str, Any]] = None
    security_checklist: Optional[Dict[str, Any]] = None
    ai_prompt: Optional[str] = None
    created_at: datetime

    class Config:
        from_attributes = True

from app.schemas.job import JobOut

# Wrap both in a single response for frontend convenience
class FullAuditResponse(BaseModel):
    business: BusinessOut
    audit: Optional[AuditReportOut] = None
    job: Optional[JobOut] = None
