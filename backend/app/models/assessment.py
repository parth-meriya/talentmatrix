from sqlalchemy import Column, Integer, String, Boolean, DateTime, ForeignKey, Float, Text, JSON
from datetime import datetime, timezone
from app.database.connection import Base
from sqlalchemy.orm import relationship

class Assessment(Base):
    __tablename__ = "assessments"
    
    id = Column(Integer, primary_key=True, index=True)
    institute_id = Column(Integer, ForeignKey("institutes.id", ondelete="CASCADE"), nullable=False, index=True)
    title = Column(String, nullable=False, index=True)
    description = Column(Text, nullable=True)
    category = Column(String, default="Technical")  # Practice Test, Official Test, Aptitude, Technical, Coding, MCQ, Subject Wise
    department = Column(String, nullable=True)
    semester = Column(Integer, nullable=True)
    instructions = Column(Text, nullable=True)
    time_limit = Column(Integer, default=30)  # duration in minutes
    pass_cutoff_percentage = Column(Float, default=60.0)
    negative_marking = Column(Float, default=0.0)
    total_questions = Column(Integer, default=0)
    shuffle_questions = Column(Boolean, default=False)
    shuffle_options = Column(Boolean, default=False)
    
    start_time = Column(DateTime, nullable=True)
    end_time = Column(DateTime, nullable=True)
    is_published = Column(Boolean, default=False)
    is_practice = Column(Boolean, default=False)
    is_draft = Column(Boolean, default=False)
    is_archived = Column(Boolean, default=False)
    
    target_type = Column(String, default="all")  # "all" or "selected"
    target_student_ids = Column(JSON, nullable=True)  # list of student IDs
    created_at = Column(DateTime, default=lambda: datetime.now(timezone.utc))

    institute = relationship("Institute", back_populates="assessments")
    questions = relationship("Question", back_populates="assessment", cascade="all, delete-orphan")
    scores = relationship("Score", back_populates="assessment", cascade="all, delete-orphan")


class Question(Base):
    __tablename__ = "questions"
    
    id = Column(Integer, primary_key=True, index=True)
    assessment_id = Column(Integer, ForeignKey("assessments.id", ondelete="CASCADE"), nullable=False, index=True)
    question_text = Column(Text, nullable=False)
    question_type = Column(String, default="mcq")  # mcq, multiple_correct, true_false, fill_in_blank, coding
    category = Column(String, default="General")  # Programming, DBMS, OS, CN, Aptitude, Reasoning, English
    difficulty = Column(String, default="Medium")  # Easy, Medium, Hard
    points = Column(Integer, default=1)
    negative_marks = Column(Float, default=0.0)
    explanation = Column(Text, nullable=True)
    tags = Column(JSON, nullable=True)
    created_at = Column(DateTime, default=lambda: datetime.now(timezone.utc))

    assessment = relationship("Assessment", back_populates="questions")
    options = relationship("Option", back_populates="question", cascade="all, delete-orphan")


class Option(Base):
    __tablename__ = "options"
    
    id = Column(Integer, primary_key=True, index=True)
    question_id = Column(Integer, ForeignKey("questions.id", ondelete="CASCADE"), nullable=False, index=True)
    option_text = Column(String, nullable=False)
    is_correct = Column(Boolean, default=False)
    created_at = Column(DateTime, default=lambda: datetime.now(timezone.utc))

    question = relationship("Question", back_populates="options")


class Score(Base):
    __tablename__ = "scores"
    
    id = Column(Integer, primary_key=True, index=True)
    student_id = Column(Integer, ForeignKey("students.id", ondelete="CASCADE"), nullable=False, index=True)
    assessment_id = Column(Integer, ForeignKey("assessments.id", ondelete="CASCADE"), nullable=False, index=True)
    marks_obtained = Column(Float, default=0.0)
    max_marks = Column(Float, default=10.0)
    time_taken_seconds = Column(Integer, default=0)
    correct_answers = Column(Integer, default=0)
    wrong_answers = Column(Integer, default=0)
    skipped_questions = Column(Integer, default=0)
    accuracy_percentage = Column(Float, default=0.0)
    rank = Column(Integer, default=1)
    percentile = Column(Float, default=100.0)
    answers_json = Column(JSON, nullable=True)  # logs of chosen option ids or code entries
    completed_at = Column(DateTime, default=lambda: datetime.now(timezone.utc))

    student = relationship("Student", back_populates="scores")
    assessment = relationship("Assessment", back_populates="scores")
