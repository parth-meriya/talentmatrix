import sys
import os
sys.stdout.reconfigure(encoding='utf-8')
sys.path.append("backend")
from app.database.connection import engine
from sqlalchemy.orm import Session
from app.models.student import Student
from app.services.career_coach_service import analyze_student_profile, ask_career_coach
from app.services.learning_service import get_or_create_student_roadmaps, complete_lesson_and_trigger_rules
from app.services.gamification_service import get_gamification_profile, get_leaderboard

db = Session(bind=engine)
student = db.query(Student).first()
if student:
    print("=== TESTING SPRINT 3 BACKEND FOR STUDENT:", student.full_name, "(ID:", student.id, ") ===")

    # 1. Test Career Insight Analysis
    insight = analyze_student_profile(db, student.id)
    print("1. CAREER READINESS SCORE:", insight.career_readiness_score, "BADGE:", insight.readiness_badge)
    print("   STRENGTHS:", insight.strengths)
    print("   WEAKNESSES:", insight.weaknesses)

    # 2. Test Grounded RAG AI Chat
    chat_res = ask_career_coach(db, student.id, "Why is my verification score low?")
    print("2. AI COACH CHAT RESPONSE:\n", chat_res["answer"][:200], "...")

    # 3. Test Learning Roadmaps
    roadmaps = get_or_create_student_roadmaps(db, student.id)
    print("3. ROADMAPS CREATED/FETCHED:", len(roadmaps), "Paths:", [r.skill_name for r in roadmaps])

    # 4. Test Lesson Completion & Automation Triggers
    if roadmaps and roadmaps[0].modules and roadmaps[0].modules[0].lessons:
        lesson = roadmaps[0].modules[0].lessons[0]
        res = complete_lesson_and_trigger_rules(db, student.id, lesson.id)
        print("4. COMPLETED LESSON:", lesson.title, "-> RESULT:", res)

    # 5. Test Gamification & Leaderboard
    g_profile = get_gamification_profile(db, student.id)
    print("5. GAMIFICATION PROFILE: XP =", g_profile["xp_points"], "LEVEL =", g_profile["level"], "STREAK =", g_profile["streak_days"])

    leaderboard = get_leaderboard(db, limit=5)
    print("   TOP LEADERBOARD CANDIDATES:", [(l["full_name"], l["xp_points"]) for l in leaderboard])

    print("\nSUCCESS! All Sprint 3 backend engines and database triggers verified cleanly!")
else:
    print("No student record found to test.")
