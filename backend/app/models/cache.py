from sqlalchemy import Column, String, DateTime, JSON, func
from app.core.database import Base

class CacheEntry(Base):
    __tablename__ = "cache_entries"

    key = Column(String(255), primary_key=True, index=True)
    value = Column(JSON, nullable=False)
    expires_at = Column(DateTime, nullable=False, index=True)
    created_at = Column(DateTime, nullable=False, default=func.now())
