from sqlalchemy import Column, Integer, String, Boolean, DateTime, ForeignKey, Float, Text, JSON
from datetime import datetime, timezone
from app.database.connection import Base
from sqlalchemy.orm import relationship


class CareerInsight(Base):
    __tablename__ = "career_insights"

    id = Column(Integer, primary_key=True, index=True)
    student_id = Column(Integer, ForeignKey("students.id", ondelete="CASCADE"), nullable=False, index=True)
    career_summary = Column(Text, nullable=True)
    strengths = Column(JSON, nullable=True)  # List of strong skills / attributes
    weaknesses = Column(JSON, nullable=True)  # List of weak skills / areas
    skill_gaps = Column(JSON, nullable=True)  # List of missing required skills
    ats_issues = Column(JSON, nullable=True)  # List of ATS formatting or keyword issues
    missing_projects = Column(JSON, nullable=True)  # List of missing recommended projects
    missing_certifications = Column(JSON, nullable=True)  # List of missing certs
    placement_eligibility_count = Column(Integer, default=0)
    career_readiness_score = Column(Float, default=0.0)
    readiness_badge = Column(String, default="Needs Improvement")
    updated_at = Column(DateTime, default=lambda: datetime.now(timezone.utc), onupdate=lambda: datetime.now(timezone.utc))

    student = relationship("Student")


class AIRecommendation(Base):
    __tablename__ = "ai_recommendations"

    id = Column(Integer, primary_key=True, index=True)
    student_id = Column(Integer, ForeignKey("students.id", ondelete="CASCADE"), nullable=False, index=True)
    category = Column(String, nullable=False, index=True)  # skill, project, course, practice_test, resume, interview
    title = Column(String, nullable=False)
    description = Column(Text, nullable=True)
    priority = Column(String, default="medium")  # high, medium, low
    difficulty = Column(String, default="Intermediate")  # Beginner, Intermediate, Advanced
    action_url = Column(String, nullable=True)
    reason = Column(Text, nullable=True)
    is_completed = Column(Boolean, default=False)
    created_at = Column(DateTime, default=lambda: datetime.now(timezone.utc))

    student = relationship("Student")


class LearningPath(Base):
    __tablename__ = "learning_paths"

    id = Column(Integer, primary_key=True, index=True)
    student_id = Column(Integer, ForeignKey("students.id", ondelete="CASCADE"), nullable=False, index=True)
    skill_name = Column(String, nullable=False, index=True)  # e.g., Python, React, SQL, DSA
    category = Column(String, default="Programming")  # Programming, Frontend, Backend, Database, Cloud, AI, Communication, Aptitude
    target_role = Column(String, default="Full-Stack Engineer")
    difficulty = Column(String, default="Intermediate")
    total_modules = Column(Integer, default=0)
    completed_modules = Column(Integer, default=0)
    progress_percentage = Column(Float, default=0.0)
    status = Column(String, default="in_progress")  # not_started, in_progress, completed
    created_at = Column(DateTime, default=lambda: datetime.now(timezone.utc))
    updated_at = Column(DateTime, default=lambda: datetime.now(timezone.utc), onupdate=lambda: datetime.now(timezone.utc))

    student = relationship("Student")
    modules = relationship("LearningModule", back_populates="path", cascade="all, delete-orphan")


class LearningModule(Base):
    __tablename__ = "learning_modules"

    id = Column(Integer, primary_key=True, index=True)
    path_id = Column(Integer, ForeignKey("learning_paths.id", ondelete="CASCADE"), nullable=False, index=True)
    title = Column(String, nullable=False)
    description = Column(Text, nullable=True)
    order_index = Column(Integer, default=1)
    is_unlocked = Column(Boolean, default=False)
    is_completed = Column(Boolean, default=False)
    xp_reward = Column(Integer, default=50)

    path = relationship("LearningPath", back_populates="modules")
    lessons = relationship("LearningLesson", back_populates="module", cascade="all, delete-orphan")


class LearningLesson(Base):
    __tablename__ = "learning_lessons"

    id = Column(Integer, primary_key=True, index=True)
    module_id = Column(Integer, ForeignKey("learning_modules.id", ondelete="CASCADE"), nullable=False, index=True)
    title = Column(String, nullable=False)
    content_type = Column(String, default="article")  # video, article, docs, practice_questions, mini_project
    description = Column(Text, nullable=True)
    resource_url = Column(String, nullable=True)
    duration_minutes = Column(Integer, default=15)
    order_index = Column(Integer, default=1)

    module = relationship("LearningModule", back_populates="lessons")


class LearningProgress(Base):
    __tablename__ = "learning_progress"

    id = Column(Integer, primary_key=True, index=True)
    student_id = Column(Integer, ForeignKey("students.id", ondelete="CASCADE"), nullable=False, index=True)
    lesson_id = Column(Integer, ForeignKey("learning_lessons.id", ondelete="CASCADE"), nullable=False, index=True)
    is_completed = Column(Boolean, default=True)
    completed_at = Column(DateTime, default=lambda: datetime.now(timezone.utc))

    student = relationship("Student")
    lesson = relationship("LearningLesson")


class StudentGamification(Base):
    __tablename__ = "student_gamification"

    id = Column(Integer, primary_key=True, index=True)
    student_id = Column(Integer, ForeignKey("students.id", ondelete="CASCADE"), nullable=False, unique=True, index=True)
    xp_points = Column(Integer, default=100)
    level = Column(Integer, default=1)
    streak_days = Column(Integer, default=1)
    last_active_date = Column(DateTime, default=lambda: datetime.now(timezone.utc))
    updated_at = Column(DateTime, default=lambda: datetime.now(timezone.utc), onupdate=lambda: datetime.now(timezone.utc))

    student = relationship("Student")


class AchievementBadge(Base):
    __tablename__ = "achievement_badges"

    id = Column(Integer, primary_key=True, index=True)
    student_id = Column(Integer, ForeignKey("students.id", ondelete="CASCADE"), nullable=False, index=True)
    title = Column(String, nullable=False)
    description = Column(Text, nullable=True)
    badge_icon = Column(String, default="🏆")
    category = Column(String, default="Learning")
    earned_at = Column(DateTime, default=lambda: datetime.now(timezone.utc))

    student = relationship("Student")


class StudentGoal(Base):
    __tablename__ = "student_goals"

    id = Column(Integer, primary_key=True, index=True)
    student_id = Column(Integer, ForeignKey("students.id", ondelete="CASCADE"), nullable=False, index=True)
    title = Column(String, nullable=False)
    goal_type = Column(String, default="daily")  # daily, weekly, monthly
    target_count = Column(Integer, default=1)
    completed_count = Column(Integer, default=0)
    is_completed = Column(Boolean, default=False)
    created_at = Column(DateTime, default=lambda: datetime.now(timezone.utc))

    student = relationship("Student")
