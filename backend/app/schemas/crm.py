from pydantic import BaseModel, EmailStr
from typing import Optional, List
from datetime import datetime

# CRM Notes
class CRMNoteBase(BaseModel):
    note_type: str  # meeting_note, invoice, project, followup
    content: str
    invoice_amount: Optional[float] = None
    project_name: Optional[str] = None
    status: Optional[str] = None  # paid, pending, in_progress, completed
    follow_up_date: Optional[datetime] = None

class CRMNoteCreate(CRMNoteBase):
    client_id: int

class CRMNoteOut(CRMNoteBase):
    id: int
    client_id: int
    created_at: datetime

    class Config:
        from_attributes = True

# Client Schemas
class ClientBase(BaseModel):
    name: str
    email: Optional[EmailStr] = None
    phone: Optional[str] = None
    company: Optional[str] = None
    status: Optional[str] = "lead"  # lead, contacted, proposal_sent, active, inactive, lost
    notes: Optional[str] = None

class ClientCreate(ClientBase):
    pass

class ClientUpdate(BaseModel):
    name: Optional[str] = None
    email: Optional[EmailStr] = None
    phone: Optional[str] = None
    company: Optional[str] = None
    status: Optional[str] = None
    notes: Optional[str] = None

class ClientOut(ClientBase):
    id: int
    user_id: int
    portal_token: Optional[str] = None
    created_at: datetime
    crm_notes: List[CRMNoteOut] = []

    class Config:
        from_attributes = True
