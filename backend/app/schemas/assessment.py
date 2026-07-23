from pydantic import BaseModel
from typing import Optional, List, Any
from datetime import datetime

class OptionCreate(BaseModel):
    option_text: str
    is_correct: bool = False

class OptionOut(BaseModel):
    id: int
    option_text: str
    is_correct: Optional[bool] = None
    
    class Config:
        from_attributes = True

class QuestionCreate(BaseModel):
    question_text: str
    points: int = 1
    question_type: str = "mcq"  # mcq, multiple_correct, true_false, fill_in_blank, coding
    category: Optional[str] = "General"  # Programming, DBMS, OS, CN, Aptitude, Reasoning, English
    difficulty: Optional[str] = "Medium"  # Easy, Medium, Hard
    negative_marks: float = 0.0
    explanation: Optional[str] = None
    tags: Optional[List[str]] = None
    options: List[OptionCreate] = []

class QuestionOut(BaseModel):
    id: int
    question_text: str
    points: int
    question_type: str
    category: Optional[str] = "General"
    difficulty: Optional[str] = "Medium"
    negative_marks: Optional[float] = 0.0
    explanation: Optional[str] = None
    tags: Optional[List[str]] = None
    options: List[OptionOut] = []
    
    class Config:
        from_attributes = True

class AssessmentCreate(BaseModel):
    title: str
    description: Optional[str] = None
    category: Optional[str] = "Technical"  # Practice Test, Official Test, Aptitude, Technical, Coding, MCQ, Subject Wise
    department: Optional[str] = None
    semester: Optional[int] = None
    instructions: Optional[str] = None
    time_limit: int = 30
    start_time: Optional[datetime] = None
    end_time: Optional[datetime] = None
    is_practice: bool = False
    pass_cutoff_percentage: float = 60.0
    negative_marking: float = 0.0
    shuffle_questions: bool = False
    shuffle_options: bool = False
    is_draft: bool = False
    target_type: str = "all"  # "all" or "selected"
    target_student_ids: Optional[List[int]] = None
    questions: List[QuestionCreate] = []

class AssessmentOut(BaseModel):
    id: int
    institute_id: int
    title: str
    description: Optional[str] = None
    category: Optional[str] = "Technical"
    department: Optional[str] = None
    semester: Optional[int] = None
    instructions: Optional[str] = None
    time_limit: int
    start_time: Optional[datetime] = None
    end_time: Optional[datetime] = None
    is_published: bool
    is_practice: bool = False
    is_draft: bool = False
    is_archived: bool = False
    pass_cutoff_percentage: float = 60.0
    negative_marking: Optional[float] = 0.0
    total_questions: Optional[int] = 0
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
    time_taken_seconds: Optional[int] = 0
    correct_answers: Optional[int] = 0
    wrong_answers: Optional[int] = 0
    skipped_questions: Optional[int] = 0
    accuracy_percentage: Optional[float] = 0.0
    rank: Optional[int] = 1
    percentile: Optional[float] = 100.0
    completed_at: datetime
    
    class Config:
        from_attributes = True

class AnswerSubmit(BaseModel):
    question_id: int
    selected_option_id: Optional[int] = None
    selected_option_ids: Optional[List[int]] = None
    text_response: Optional[str] = None

class ScoreSubmitRequest(BaseModel):
    answers: List[AnswerSubmit]
    time_taken_seconds: Optional[int] = 0
