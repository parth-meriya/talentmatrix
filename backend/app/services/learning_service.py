from sqlalchemy.orm import Session
from datetime import datetime, timezone
from typing import List, Dict, Any
from app.models.student import Student, Skill, Project
from app.models.learning import (
    LearningPath, LearningModule, LearningLesson, LearningProgress,
    CareerInsight, AIRecommendation
)
from app.services.verification_engine import calculate_verification_score
from app.services.gamification_service import award_xp
from app.services.notification_service import notify_user


# Seed Roadmap Curated Content Blueprint
CURATED_ROADMAP_BLUEPRINTS = {
    "Python": {
        "category": "Programming",
        "target_role": "Backend / Data Engineer",
        "difficulty": "Beginner to Advanced",
        "modules": [
            {
                "title": "Python Syntax & Core Mechanics",
                "description": "Variables, Data Types, Control Flow, and Functions.",
                "xp": 50,
                "lessons": [
                    {"title": "Python Syntax & Variables", "type": "docs", "url": "https://docs.python.org/3/tutorial/", "duration": 20},
                    {"title": "Functions & Control Loops", "type": "video", "url": "https://www.youtube.com/watch?v=rfscVS0vtbw", "duration": 30},
                    {"title": "Practice Questions: Syntax & Loops", "type": "practice_questions", "url": "/student/tests", "duration": 15}
                ]
            },
            {
                "title": "Object-Oriented Programming (OOP)",
                "description": "Classes, Inheritance, Polymorphism, and Encapsulation.",
                "xp": 75,
                "lessons": [
                    {"title": "OOP Principles in Python", "type": "article", "url": "https://realpython.com/python3-object-oriented-programming/", "duration": 25},
                    {"title": "Mini Project: Bank Account Simulator", "type": "mini_project", "url": "https://github.com/topics/python-beginner-projects", "duration": 60}
                ]
            },
            {
                "title": "FastAPI Web Framework & Databases",
                "description": "Building High-Performance REST APIs with SQLAlchemy & Pydantic.",
                "xp": 100,
                "lessons": [
                    {"title": "FastAPI Quickstart Guide", "type": "docs", "url": "https://fastapi.tiangolo.com/", "duration": 30},
                    {"title": "Full-Stack Project: REST API Microservice", "type": "mini_project", "url": "https://github.com/topics/fastapi", "duration": 90}
                ]
            }
        ]
    },
    "React": {
        "category": "Frontend",
        "target_role": "Frontend Developer",
        "difficulty": "Intermediate",
        "modules": [
            {
                "title": "React Components & JSX",
                "description": "Understanding Virtual DOM, JSX Syntax, and Functional Components.",
                "xp": 50,
                "lessons": [
                    {"title": "React Docs: Describing the UI", "type": "docs", "url": "https://react.dev/learn", "duration": 20},
                    {"title": "Props & Component Architecture", "type": "video", "url": "https://www.youtube.com/watch?v=SqcY0GlETPk", "duration": 35}
                ]
            },
            {
                "title": "React Hooks & State Management",
                "description": "useState, useEffect, useContext, and Custom Hooks.",
                "xp": 75,
                "lessons": [
                    {"title": "Managing State in React", "type": "article", "url": "https://react.dev/learn/managing-state", "duration": 30},
                    {"title": "Mini Project: Interactive Task Board", "type": "mini_project", "url": "https://github.com/topics/react-projects", "duration": 60}
                ]
            }
        ]
    },
    "SQL": {
        "category": "Database",
        "target_role": "Database Administrator / Backend Engineer",
        "difficulty": "Beginner to Intermediate",
        "modules": [
            {
                "title": "Relational Database Fundamentals & DDL",
                "description": "Tables, Constraints, Primary Keys, and Foreign Keys.",
                "xp": 50,
                "lessons": [
                    {"title": "SQL Query Syntax Guide", "type": "docs", "url": "https://www.w3schools.com/sql/", "duration": 20},
                    {"title": "SELECT & WHERE Clause Exercises", "type": "practice_questions", "url": "/student/tests", "duration": 25}
                ]
            },
            {
                "title": "Joins, Aggregations, & Indexing",
                "description": "INNER JOIN, LEFT JOIN, GROUP BY, and Query Optimization.",
                "xp": 80,
                "lessons": [
                    {"title": "SQL Joins Deep Dive", "type": "video", "url": "https://www.youtube.com/watch?v=9yeOJ0ZMUYw", "duration": 40},
                    {"title": "Mini Project: Complex E-Commerce Queries", "type": "mini_project", "url": "https://github.com/topics/sql-project", "duration": 45}
                ]
            }
        ]
    }
}


def get_or_create_student_roadmaps(db: Session, student_id: int) -> List[LearningPath]:
    """
    Ensures every student has curated active learning roadmaps.
    """
    existing_paths = db.query(LearningPath).filter(LearningPath.student_id == student_id).all()
    if existing_paths:
        return existing_paths

    created_paths = []
    for skill_name, spec in CURATED_ROADMAP_BLUEPRINTS.items():
        total_mods = len(spec["modules"])
        path = LearningPath(
            student_id=student_id,
            skill_name=skill_name,
            category=spec["category"],
            target_role=spec["target_role"],
            difficulty=spec["difficulty"],
            total_modules=total_mods,
            completed_modules=0,
            progress_percentage=0.0,
            status="in_progress"
        )
        db.add(path)
        db.commit()
        db.refresh(path)

        for m_idx, mod_spec in enumerate(spec["modules"], 1):
            mod = LearningModule(
                path_id=path.id,
                title=mod_spec["title"],
                description=mod_spec["description"],
                order_index=m_idx,
                is_unlocked=(m_idx == 1),
                is_completed=False,
                xp_reward=mod_spec["xp"]
            )
            db.add(mod)
            db.commit()
            db.refresh(mod)

            for l_idx, l_spec in enumerate(mod_spec["lessons"], 1):
                lesson = LearningLesson(
                    module_id=mod.id,
                    title=l_spec["title"],
                    content_type=l_spec["type"],
                    description=f"Resource for {l_spec['title']}",
                    resource_url=l_spec["url"],
                    duration_minutes=l_spec["duration"],
                    order_index=l_idx
                )
                db.add(lesson)
            db.commit()

        created_paths.append(path)

    return created_paths


def complete_lesson_and_trigger_rules(db: Session, student_id: int, lesson_id: int) -> Dict[str, Any]:
    """
    Marks a lesson completed, unlocks next modules, awards XP,
    and updates Candidate Verification Score automatically.
    """
    lesson = db.query(LearningLesson).filter(LearningLesson.id == lesson_id).first()
    if not lesson:
        raise ValueError(f"Lesson ID {lesson_id} not found.")

    # Record lesson completion
    prog = db.query(LearningProgress).filter(
        LearningProgress.student_id == student_id,
        LearningProgress.lesson_id == lesson_id
    ).first()

    if not prog:
        prog = LearningProgress(student_id=student_id, lesson_id=lesson_id, is_completed=True)
        db.add(prog)
        db.commit()

    module = db.query(LearningModule).filter(LearningModule.id == lesson.module_id).first()
    path = db.query(LearningPath).filter(LearningPath.id == module.path_id).first()

    # Check if all lessons in module are completed
    all_lessons = db.query(LearningLesson).filter(LearningLesson.module_id == module.id).all()
    completed_lesson_ids = set(
        p.lesson_id for p in db.query(LearningProgress).filter(
            LearningProgress.student_id == student_id,
            LearningProgress.is_completed == True
        ).all()
    )

    all_done = all(l.id in completed_lesson_ids for l in all_lessons)

    xp_earned = 25
    module_unlocked = False

    if all_done and not module.is_completed:
        module.is_completed = True
        xp_earned += module.xp_reward

        # Unlock next module in path
        next_mod = db.query(LearningModule).filter(
            LearningModule.path_id == path.id,
            LearningModule.order_index == module.order_index + 1
        ).first()

        if next_mod:
            next_mod.is_unlocked = True
            module_unlocked = True

        # Update path progress
        completed_mods_count = db.query(LearningModule).filter(
            LearningModule.path_id == path.id,
            LearningModule.is_completed == True
        ).count()

        path.completed_modules = completed_mods_count
        path.progress_percentage = round((completed_mods_count / path.total_modules) * 100.0, 1)
        if path.completed_modules >= path.total_modules:
            path.status = "completed"

        db.commit()

    # Award XP
    gamification = award_xp(db, student_id, xp_earned, reason=f"Completed lesson: {lesson.title}")

    # Recalculate Verification Score
    try:
        calculate_verification_score(db, student_id, reason_event=f"Completed Learning Lesson '{lesson.title}'")
    except Exception:
        pass

    # Send Notification
    student = db.query(Student).filter(Student.id == student_id).first()
    if student and student.user_id:
        notify_user(
            db=db,
            user_id=student.user_id,
            title="🎯 Learning Lesson Completed!",
            message=f"You earned +{xp_earned} XP for completing '{lesson.title}'. Keep up the streak!"
        )

    return {
        "message": f"Lesson '{lesson.title}' completed successfully!",
        "xp_earned": xp_earned,
        "total_xp": gamification.xp_points,
        "level": gamification.level,
        "module_completed": all_done,
        "next_module_unlocked": module_unlocked,
        "path_progress": path.progress_percentage
    }


def handle_low_assessment_automation(db: Session, student_id: int, assessment_title: str, percentage: float):
    """
    Automation Rule: If assessment score < 60%, auto-assign practice roadmap & recommendation.
    """
    if percentage >= 60.0:
        return

    rec = AIRecommendation(
        student_id=student_id,
        category="practice_test",
        title=f"Practice Booster: Re-evaluate {assessment_title}",
        description=f"Your score on '{assessment_title}' was {percentage:.1f}%. Complete the practice roadmap before re-attempting.",
        priority="high",
        difficulty="Intermediate",
        action_url="/student/roadmap",
        reason="Score below 60% threshold triggers automated skill booster."
    )
    db.add(rec)
    db.commit()
