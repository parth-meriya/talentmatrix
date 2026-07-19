from pydantic import BaseModel
from typing import Optional, List, Dict, Any
from datetime import datetime

class ProposalBase(BaseModel):
    title: str = "Website Development Proposal"
    summary: Optional[str] = None
    website_scope: Optional[Dict[str, Any]] = None
    timeline: Optional[str] = None
    pricing: Optional[Dict[str, Any]] = None
    deliverables: Optional[List[str]] = None
    technology_stack: Optional[Dict[str, Any]] = None
    maintenance_plan: Optional[str] = None
    status: str = "draft"  # draft, sent, accepted, declined
    pdf_url: Optional[str] = None

class ProposalCreate(ProposalBase):
    client_id: int
    business_id: Optional[int] = None

class ProposalUpdate(BaseModel):
    title: Optional[str] = None
    summary: Optional[str] = None
    website_scope: Optional[Dict[str, Any]] = None
    timeline: Optional[str] = None
    pricing: Optional[Dict[str, Any]] = None
    deliverables: Optional[List[str]] = None
    technology_stack: Optional[Dict[str, Any]] = None
    maintenance_plan: Optional[str] = None
    status: Optional[str] = None
    pdf_url: Optional[str] = None

class ProposalOut(ProposalBase):
    id: int
    client_id: int
    business_id: Optional[int] = None
    created_at: datetime

    class Config:
        from_attributes = True

class ProposalGenerateRequest(BaseModel):
    client_id: int
    business_id: int
    custom_pricing_total: Optional[float] = None
    notes: Optional[str] = None
