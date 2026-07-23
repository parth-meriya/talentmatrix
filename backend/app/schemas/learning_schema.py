from pydantic import BaseModel
from typing import Optional, List, Dict, Any
from datetime import datetime


class CareerInsightOut(BaseModel):
    id: int
    student_id: int
    career_summary: Optional[str] = None
    strengths: List[str] = []
    weaknesses: List[str] = []
    skill_gaps: List[str] = []
    ats_issues: List[str] = []
    missing_projects: List[str] = []
    missing_certifications: List[str] = []
    placement_eligibility_count: int = 0
    career_readiness_score: float = 0.0
    readiness_badge: str = "Needs Improvement"
    updated_at: datetime

    class Config:
        from_attributes = True


class AIRecommendationOut(BaseModel):
    id: int
    student_id: int
    category: str
    title: str
    description: Optional[str] = None
    priority: str = "medium"
    difficulty: str = "Intermediate"
    action_url: Optional[str] = None
    reason: Optional[str] = None
    is_completed: bool = False
    created_at: datetime

    class Config:
        from_attributes = True


class LearningLessonOut(BaseModel):
    id: int
    module_id: int
    title: str
    content_type: str
    description: Optional[str] = None
    resource_url: Optional[str] = None
    duration_minutes: int = 15
    order_index: int = 1
    is_completed: bool = False

    class Config:
        from_attributes = True


class LearningModuleOut(BaseModel):
    id: int
    path_id: int
    title: str
    description: Optional[str] = None
    order_index: int = 1
    is_unlocked: bool = False
    is_completed: bool = False
    xp_reward: int = 50
    lessons: List[LearningLessonOut] = []

    class Config:
        from_attributes = True


class LearningPathOut(BaseModel):
    id: int
    student_id: int
    skill_name: str
    category: str
    target_role: str
    difficulty: str
    total_modules: int
    completed_modules: int
    progress_percentage: float
    status: str
    created_at: datetime
    modules: List[LearningModuleOut] = []

    class Config:
        from_attributes = True


class AIChatRequest(BaseModel):
    query: str


class AIChatResponse(BaseModel):
    query: str
    answer: str
    grounded_context: Dict[str, Any] = {}
    suggested_actions: List[str] = []


class GamificationProfileOut(BaseModel):
    xp_points: int = 100
    level: int = 1
    next_level_xp: int = 500
    streak_days: int = 1
    badges_count: int = 0
    recent_badges: List[Dict[str, Any]] = []
    daily_goals: List[Dict[str, Any]] = []


class LeaderboardEntry(BaseModel):
    rank: int
    student_id: int
    full_name: str
    enrollment_number: str
    xp_points: int
    level: int
    streak_days: int
    badge: str
