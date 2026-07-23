from sqlalchemy.orm import Session
from datetime import datetime, timezone, timedelta
from typing import List, Dict, Any
from app.models.student import Student
from app.models.learning import StudentGamification, AchievementBadge, StudentGoal
from app.services.notification_service import notify_user


def award_xp(db: Session, student_id: int, xp_amount: int, reason: str = "Completed Learning Activity") -> StudentGamification:
    """
    Awards XP points to a student, updates levels, badges, and active streak days.
    """
    record = db.query(StudentGamification).filter(StudentGamification.student_id == student_id).first()
    if not record:
        record = StudentGamification(student_id=student_id, xp_points=100, level=1, streak_days=1)
        db.add(record)
        db.commit()
        db.refresh(record)

    old_level = record.level
    record.xp_points += xp_amount
    new_level = (record.xp_points // 500) + 1
    record.level = new_level

    # Update Streak Days
    now = datetime.now(timezone.utc)
    if record.last_active_date:
        days_diff = (now.date() - record.last_active_date.date()).days
        if days_diff == 1:
            record.streak_days += 1
        elif days_diff > 1:
            record.streak_days = 1
    else:
        record.streak_days = 1

    record.last_active_date = now

    # Level Up Event
    if new_level > old_level:
        badge_title = f"Level {new_level} Scholar 🎓"
        badge = AchievementBadge(
            student_id=student_id,
            title=badge_title,
            description=f"Reached Level {new_level} on TalentMatrix!",
            badge_icon="🌟",
            category="Level"
        )
        db.add(badge)

        student = db.query(Student).filter(Student.id == student_id).first()
        if student and student.user_id:
            notify_user(
                db=db,
                user_id=student.user_id,
                title="🎉 LEVEL UP!",
                message=f"Congratulations! You leveled up to Level {new_level}! (+{xp_amount} XP)"
            )

    db.commit()
    db.refresh(record)
    return record


def get_gamification_profile(db: Session, student_id: int) -> Dict[str, Any]:
    """
    Returns full gamification breakdown for student dashboard.
    """
    record = db.query(StudentGamification).filter(StudentGamification.student_id == student_id).first()
    if not record:
        record = award_xp(db, student_id, 0, "Initial Profile")

    badges = db.query(AchievementBadge).filter(AchievementBadge.student_id == student_id).order_by(AchievementBadge.id.desc()).all()
    goals = db.query(StudentGoal).filter(StudentGoal.student_id == student_id).all()

    if not goals:
        default_goals = [
            StudentGoal(student_id=student_id, title="Complete 1 Roadmap Lesson Today", goal_type="daily", target_count=1),
            StudentGoal(student_id=student_id, title="Earn 200 XP Points This Week", goal_type="weekly", target_count=200),
            StudentGoal(student_id=student_id, title="Achieve 8.0+ Verification Score Growth", goal_type="monthly", target_count=8)
        ]
        for g in default_goals:
            db.add(g)
        db.commit()
        goals = db.query(StudentGoal).filter(StudentGoal.student_id == student_id).all()

    next_level_xp = record.level * 500

    return {
        "xp_points": record.xp_points,
        "level": record.level,
        "next_level_xp": next_level_xp,
        "streak_days": record.streak_days,
        "badges_count": len(badges),
        "recent_badges": [{
            "id": b.id,
            "title": b.title,
            "description": b.description,
            "badge_icon": b.badge_icon,
            "earned_at": b.earned_at.strftime("%Y-%m-%d")
        } for b in badges],
        "daily_goals": [{
            "id": g.id,
            "title": g.title,
            "goal_type": g.goal_type,
            "target_count": g.target_count,
            "completed_count": g.completed_count,
            "is_completed": g.is_completed
        } for g in goals]
    }


def get_leaderboard(db: Session, limit: int = 10) -> List[Dict[str, Any]]:
    """
    Returns top learners ranked by total XP points across the platform.
    """
    records = db.query(StudentGamification).order_by(StudentGamification.xp_points.desc()).limit(limit).all()
    leaderboard = []

    for rank, rec in enumerate(records, 1):
        student = db.query(Student).filter(Student.id == rec.student_id).first()
        if student:
            leaderboard.append({
                "rank": rank,
                "student_id": student.id,
                "full_name": student.full_name,
                "enrollment_number": student.enrollment_number,
                "xp_points": rec.xp_points,
                "level": rec.level,
                "streak_days": rec.streak_days,
                "badge": "Top Learner 🏆" if rank <= 3 else "Rising Scholar 🌟"
            })

    return leaderboard
