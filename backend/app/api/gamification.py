from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session
from app.core.database import get_db
from app.auth.auth_bearer import get_current_user, RoleChecker
from app.models.user import User
from app.models.student import Student
from app.schemas.learning_schema import GamificationProfileOut, LeaderboardEntry
from app.services.gamification_service import get_gamification_profile, get_leaderboard
from typing import List, Dict, Any

router = APIRouter(prefix="/gamification", tags=["Gamification & Leaderboard"])


@router.get("/profile", response_model=GamificationProfileOut)
def get_student_gamification_profile(
    current_user: User = Depends(RoleChecker(["student"])),
    db: Session = Depends(get_db)
):
    """
    Returns XP points, level, active streak days, unlocked badges, and daily goals.
    """
    student = db.query(Student).filter(Student.user_id == current_user.id).first()
    if not student:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Student profile not found.")

    res = get_gamification_profile(db, student.id)
    return GamificationProfileOut(
        xp_points=res["xp_points"],
        level=res["level"],
        next_level_xp=res["next_level_xp"],
        streak_days=res["streak_days"],
        badges_count=res["badges_count"],
        recent_badges=res["recent_badges"],
        daily_goals=res["daily_goals"]
    )


@router.get("/leaderboard", response_model=List[LeaderboardEntry])
def get_platform_leaderboard(
    limit: int = 10,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    """
    Returns top learners ranked by total XP across the platform.
    """
    return get_leaderboard(db, limit=limit)
