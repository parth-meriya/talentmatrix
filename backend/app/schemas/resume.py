from pydantic import BaseModel
from typing import Optional, Dict, Any
from datetime import datetime

class ResumeOut(BaseModel):
    id: int
    student_id: int
    file_url: str
    file_name: str
    file_type: str
    parsed_data: Optional[Dict[str, Any]] = None
    created_at: datetime
    
    class Config:
        from_attributes = True

class ResumeAnalysisOut(BaseModel):
    id: int
    parsed_data: Dict[str, Any]
    
    class Config:
        from_attributes = True
