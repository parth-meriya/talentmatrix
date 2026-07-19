from pydantic import BaseModel
from typing import Any, Dict, Optional
from datetime import datetime

class JobBase(BaseModel):
    task_name: str
    payload: Optional[Dict[str, Any]] = None

class JobOut(BaseModel):
    id: str
    task_name: str
    status: str
    payload: Optional[Dict[str, Any]] = None
    result: Optional[Dict[str, Any]] = None
    error: Optional[str] = None
    retries: int
    max_retries: int
    created_at: datetime
    updated_at: datetime

    class Config:
        from_attributes = True

class JobStatusResponse(BaseModel):
    id: str
    status: str
    progress: float  # e.g., 0.0 to 100.0 or intermediate state percentage
    result: Optional[Dict[str, Any]] = None
    error: Optional[str] = None
