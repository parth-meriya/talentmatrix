from sqlalchemy import Column, Integer, String, Float, ForeignKey, DateTime, Text
from sqlalchemy.orm import relationship
from datetime import datetime, timezone
from app.core.database import Base

class CRMNote(Base):
    __tablename__ = "crm_notes"

    id = Column(Integer, primary_key=True, index=True)
    client_id = Column(Integer, ForeignKey("clients.id", ondelete="CASCADE"), nullable=False, index=True)
    
    note_type = Column(String, nullable=False) # meeting_note, invoice, project, followup
    content = Column(Text, nullable=False)
    
    # Context-specific fields (for Invoice or Project details)
    invoice_amount = Column(Float, nullable=True)
    project_name = Column(String, nullable=True)
    status = Column(String, nullable=True) # paid, pending, in_progress, completed
    follow_up_date = Column(DateTime, nullable=True)
    
    created_at = Column(DateTime, default=lambda: datetime.now(timezone.utc))

    # Relationships
    client = relationship("Client", back_populates="crm_notes")
