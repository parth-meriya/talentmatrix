from pydantic import BaseModel
from typing import Optional, List, Any
from datetime import datetime

class OptionCreate(BaseModel):
    option_text: str
    is_correct: bool = False

class OptionOut(BaseModel):
    id: int
    option_text: str
    
    class Config:
        from_attributes = True

class QuestionCreate(BaseModel):
    question_text: str
    points: int = 1
    question_type: str = "mcq"
    options: List[OptionCreate] = []

class QuestionOut(BaseModel):
    id: int
    question_text: str
    points: int
    question_type: str
    options: List[OptionOut] = []
    
    class Config:
        from_attributes = True

class AssessmentCreate(BaseModel):
    title: str
    description: Optional[str] = None
    time_limit: int = 30
    start_time: Optional[datetime] = None
    end_time: Optional[datetime] = None
    is_practice: bool = False
    pass_cutoff_percentage: float = 60.0
    target_type: str = "all"  # "all" or "selected"
    target_student_ids: Optional[List[int]] = None
    questions: List[QuestionCreate] = []

class AssessmentOut(BaseModel):
    id: int
    institute_id: int
    title: str
    description: Optional[str] = None
    time_limit: int
    start_time: Optional[datetime] = None
    end_time: Optional[datetime] = None
    is_published: bool
    is_practice: bool = False
    pass_cutoff_percentage: float = 60.0
    target_type: Optional[str] = "all"
    target_student_ids: Optional[List[int]] = None
    created_at: datetime
    
    class Config:
        from_attributes = True

class AssessmentDetailOut(AssessmentOut):
    questions: List[QuestionOut] = []

class ScoreOut(BaseModel):
    id: int
    student_id: int
    assessment_id: int
    marks_obtained: float
    max_marks: float
    completed_at: datetime
    
    class Config:
        from_attributes = True

class AnswerSubmit(BaseModel):
    question_id: int
    selected_option_id: int

class ScoreSubmitRequest(BaseModel):
    answers: List[AnswerSubmit]
