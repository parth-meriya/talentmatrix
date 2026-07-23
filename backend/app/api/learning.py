from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session
from app.core.database import get_db
from app.auth.auth_bearer import get_current_user, RoleChecker
from app.models.user import User
from app.models.student import Student
from app.models.learning import LearningPath, LearningModule, LearningLesson, LearningProgress
from app.schemas.learning_schema import LearningPathOut
from app.services.learning_service import get_or_create_student_roadmaps, complete_lesson_and_trigger_rules
from typing import List, Dict, Any

router = APIRouter(prefix="/learning", tags=["Learning & Skill Roadmap"])


@router.get("/roadmaps", response_model=List[LearningPathOut])
def get_student_roadmaps(
    current_user: User = Depends(RoleChecker(["student"])),
    db: Session = Depends(get_db)
):
    """
    Returns active curated skill roadmaps for the logged-in student.
    """
    student = db.query(Student).filter(Student.user_id == current_user.id).first()
    if not student:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Student profile not found.")

    roadmaps = get_or_create_student_roadmaps(db, student.id)
    return roadmaps


@router.get("/roadmaps/{path_id}", response_model=LearningPathOut)
def get_roadmap_details(
    path_id: int,
    current_user: User = Depends(RoleChecker(["student"])),
    db: Session = Depends(get_db)
):
    """
    Returns specific roadmap details including modules and lessons.
    """
    student = db.query(Student).filter(Student.user_id == current_user.id).first()
    if not student:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Student profile not found.")

    path = db.query(LearningPath).filter(LearningPath.id == path_id, LearningPath.student_id == student.id).first()
    if not path:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Learning roadmap path not found.")

    # Mark completed lessons in nested structure
    completed_lesson_ids = set(
        p.lesson_id for p in db.query(LearningProgress).filter(
            LearningProgress.student_id == student.id,
            LearningProgress.is_completed == True
        ).all()
    )

    for mod in path.modules:
        for l in mod.lessons:
            l.is_completed = (l.id in completed_lesson_ids)

    return path


@router.post("/lessons/{lesson_id}/complete", response_model=Dict[str, Any])
def complete_lesson_endpoint(
    lesson_id: int,
    current_user: User = Depends(RoleChecker(["student"])),
    db: Session = Depends(get_db)
):
    """
    Marks a lesson complete, unlocks next modules, awards XP, and updates Candidate Verification Score.
    """
    student = db.query(Student).filter(Student.user_id == current_user.id).first()
    if not student:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Student profile not found.")

    res = complete_lesson_and_trigger_rules(db, student.id, lesson_id)
    return res
