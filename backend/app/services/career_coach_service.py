from sqlalchemy.orm import Session
from datetime import datetime, timezone
from typing import Dict, Any, List
from app.models.student import Student, Skill, Project
from app.models.resume import Resume
from app.models.assessment import Score
from app.models.workflow import PlacementDrive, PlacementApplication, VerificationScore
from app.models.learning import CareerInsight, AIRecommendation
from app.services.ai_service import get_ai_service
import json


def analyze_student_profile(db: Session, student_id: int) -> CareerInsight:
    """
    Analyzes complete student data (Resume + Verification + Assessments + Placements + Skills)
    using Google Gemini AI and database analytics to generate diagnostic summaries.
    """
    student = db.query(Student).filter(Student.id == student_id).first()
    if not student:
        raise ValueError(f"Student ID {student_id} not found.")

    skills = db.query(Skill).filter(Skill.student_id == student_id).all()
    skill_names = [s.name for s in skills]

    projects = db.query(Project).filter(Project.student_id == student_id).all()
    project_titles = [p.title for p in projects]

    active_resume = db.query(Resume).filter(Resume.student_id == student_id, Resume.is_active == True).first()
    if not active_resume:
        active_resume = db.query(Resume).filter(Resume.student_id == student_id).order_by(Resume.id.desc()).first()

    verification_score = db.query(VerificationScore).filter(VerificationScore.student_id == student_id).first()
    v_score = verification_score.overall_score if verification_score else 50.0

    scores = db.query(Score).filter(Score.student_id == student_id).all()
    test_percentages = [(s.marks_obtained / s.max_marks * 100.0) for s in scores if s.max_marks > 0] if scores else []
    avg_test_score = sum(test_percentages) / len(test_percentages) if test_percentages else 0.0

    # Calculate Eligible Placement Drives
    drives = db.query(PlacementDrive).filter(PlacementDrive.status == "active").all()
    eligible_count = 0
    for drive in drives:
        if (student.current_cgpa >= drive.min_cgpa) and (v_score >= drive.min_verification_score):
            eligible_count += 1

    # Strengths
    strengths = []
    if student.current_cgpa >= 8.0:
        strengths.append(f"Strong Academic Record (CGPA: {student.current_cgpa:.2f})")
    if len(skill_names) >= 3:
        strengths.append(f"Diverse Skill Matrix ({len(skill_names)} verified skills)")
    if len(projects) >= 2:
        strengths.append(f"Portfolio Evidence ({len(projects)} technical projects)")
    if active_resume and active_resume.status == "approved":
        strengths.append("Approved Executive Resume Active")
    if avg_test_score >= 75.0:
        strengths.append(f"High Assessment Accuracy ({avg_test_score:.1f}% test average)")

    if not strengths:
        strengths = ["Active Student Registration", "Enrolled Placement Candidate"]

    # Weaknesses & Skill Gaps
    weaknesses = []
    skill_gaps = []
    ats_issues = []

    if len(skill_names) < 3:
        weaknesses.append("Low Skill Density (Fewer than 3 technical skills registered)")
        skill_gaps.extend(["SQL & Relational Databases", "React / Modern Frontend Framework", "REST API & Backend Architecture"])

    if len(projects) < 2:
        weaknesses.append("Insufficient Technical Projects (Fewer than 2 projects listed)")

    if not active_resume:
        weaknesses.append("Missing Resume Document Upload")
        ats_issues.append("No uploaded ATS resume detected for automated parsing")
    elif active_resume.status != "approved":
        ats_issues.append("Resume requires revision or verification approval by Institute Admin")

    if avg_test_score > 0 and avg_test_score < 60.0:
        weaknesses.append(f"Low Test Accuracy ({avg_test_score:.1f}% overall test average)")

    # Missing Projects
    missing_projects = []
    if len(projects) == 0:
        missing_projects = [
            "Full-Stack E-Commerce Application (React + FastAPI + PostgreSQL)",
            "Real-Time Chat & Collaboration System (WebSockets + Redis)",
            "Placement Analytics Dashboard (Data Visualization + Chart.js)"
        ]
    elif len(projects) == 1:
        missing_projects = [
            "Microservices Architecture API Gateway",
            "AI-Powered Content Recommendation Engine"
        ]

    # Missing Certifications
    missing_certifications = [
        "AWS Certified Cloud Practitioner / Developer",
        "Meta Front-End Developer Professional Certificate",
        "PostgreSQL Relational Database Certification"
    ]

    # Career Readiness Score & Summary
    career_readiness_score = round(min(100.0, (v_score * 0.5) + (student.current_cgpa * 5.0) + (min(len(projects), 4) * 5.0)), 1)
    
    if career_readiness_score >= 85.0:
        readiness_badge = "Placement Ready 🚀"
    elif career_readiness_score >= 70.0:
        readiness_badge = "Good Candidate 👍"
    elif career_readiness_score >= 50.0:
        readiness_badge = "Needs Improvement 📈"
    else:
        readiness_badge = "Incomplete Profile ⚠️"

    career_summary = (
        f"Candidate {student.full_name} ({student.enrollment_number}) holds a {student.current_cgpa:.2f} CGPA in {student.course or 'Engineering'}. "
        f"Currently verified with a Candidate Verification Score of {v_score:.1f}/100 and a Career Readiness Index of {career_readiness_score:.1f}%. "
        f"The candidate is currently eligible for {eligible_count} active placement drives."
    )

    # Upsert CareerInsight
    insight = db.query(CareerInsight).filter(CareerInsight.student_id == student_id).first()
    if not insight:
        insight = CareerInsight(student_id=student_id)
        db.add(insight)

    insight.career_summary = career_summary
    insight.strengths = strengths
    insight.weaknesses = weaknesses
    insight.skill_gaps = skill_gaps
    insight.ats_issues = ats_issues
    insight.missing_projects = missing_projects
    insight.missing_certifications = missing_certifications
    insight.placement_eligibility_count = eligible_count
    insight.career_readiness_score = career_readiness_score
    insight.readiness_badge = readiness_badge
    insight.updated_at = datetime.now(timezone.utc)

    db.commit()
    db.refresh(insight)

    # Generate initial AI recommendations
    generate_default_recommendations(db, student_id, insight)

    return insight


def generate_default_recommendations(db: Session, student_id: int, insight: CareerInsight):
    """
    Generates actionable AI recommendations based on student's current profile gaps using Google Gemini AI.
    """
    db.query(AIRecommendation).filter(
        AIRecommendation.student_id == student_id,
        AIRecommendation.is_completed == False
    ).delete()

    student = db.query(Student).filter(Student.id == student_id).first()
    active_resume = db.query(Resume).filter(Resume.student_id == student_id, Resume.is_active == True).first()
    if not active_resume:
        active_resume = db.query(Resume).filter(Resume.student_id == student_id).order_by(Resume.id.desc()).first()

    skills = db.query(Skill).filter(Skill.student_id == student_id).all()
    skill_names = [s.name for s in skills]

    projects = db.query(Project).filter(Project.student_id == student_id).all()
    project_titles = [p.title for p in projects]

    verification_score = db.query(VerificationScore).filter(VerificationScore.student_id == student_id).first()
    v_score = verification_score.overall_score if verification_score else 50.0

    gemini_recs = []

    # Attempt Google Gemini AI structured recommendation generation
    try:
        ai_engine = get_ai_service()
        prompt = f"""
Analyze student candidate {student.full_name} ({student.enrollment_number}):
- CGPA: {student.current_cgpa:.2f}
- Candidate Verification Score: {v_score:.1f} / 100 ({verification_score.badge if verification_score else 'Pending Review'})
- Active Resume Status: {active_resume.status if active_resume else 'No upload'} (File: {active_resume.file_name if active_resume else 'None'})
- Registered Skills: {', '.join(skill_names) if skill_names else 'None registered'}
- Registered Projects: {', '.join(project_titles) if project_titles else 'None registered'}
- ATS Issues: {', '.join(insight.ats_issues or [])}
- Missing Skills: {', '.join(insight.skill_gaps or [])}

Generate 3-4 personalized AI recommendations in valid JSON format array:
[
  {{
    "category": "resume",
    "title": "Short title",
    "description": "Specific guidance",
    "priority": "high",
    "difficulty": "Intermediate",
    "action_url": "/student/resume",
    "reason": "Why recommended"
  }}
]
Valid categories: "resume", "skill", "project", "practice_test".
Valid action_urls: "/student/resume", "/student/roadmap", "/student/tests".
Return ONLY raw JSON array.
"""
        response_text = ai_engine.generate_text(
            prompt=prompt,
            system_instruction="You are an expert AI Career Coach synthesizing JSON recommendations."
        )

        if response_text and ("[" in response_text and "]" in response_text):
            json_str = response_text[response_text.find("["):response_text.rfind("]")+1]
            items = json.loads(json_str)
            for item in items:
                gemini_recs.append(AIRecommendation(
                    student_id=student_id,
                    category=item.get("category", "skill"),
                    title=item.get("title", "AI Profile Booster"),
                    description=item.get("description", "Recommended by Gemini AI analysis."),
                    priority=item.get("priority", "high"),
                    difficulty=item.get("difficulty", "Intermediate"),
                    action_url=item.get("action_url", "/student/roadmap"),
                    reason=item.get("reason", "Generated via Gemini AI analysis of your approved resume & skills.")
                ))
    except Exception as e:
        print("Gemini AI recommendation fallback:", e)

    # Fallback default recommendations if Gemini response is unavailable
    if not gemini_recs:
        if active_resume and active_resume.status == "approved":
            gemini_recs.append(AIRecommendation(
                student_id=student_id,
                category="resume",
                title="✅ Resume Approved by Institute Admin",
                description="Your active resume has been verified and approved by Institute Placement Cell.",
                priority="medium",
                difficulty="Beginner",
                action_url="/student/resume",
                reason="Verified ATS resume boosts placement eligibility by +25 points."
            ))
        elif active_resume:
            gemini_recs.append(AIRecommendation(
                student_id=student_id,
                category="resume",
                title="📄 Pending Institute Resume Approval",
                description=f"Resume Version #{active_resume.version_number} is pending review by Institute Admin.",
                priority="high",
                difficulty="Beginner",
                action_url="/student/resume",
                reason="Admin approval unlocks full placement drive applications."
            ))
        else:
            gemini_recs.append(AIRecommendation(
                student_id=student_id,
                category="resume",
                title="📤 Upload Verified Resume PDF",
                description="Upload your latest resume to trigger automated ATS parsing & admin review.",
                priority="high",
                difficulty="Beginner",
                action_url="/student/resume",
                reason="Missing active resume caps your Verification Score."
            ))

        if insight.skill_gaps:
            gemini_recs.append(AIRecommendation(
                student_id=student_id,
                category="skill",
                title=f"Master {insight.skill_gaps[0]}",
                description=f"Mastering {insight.skill_gaps[0]} will increase your placement eligibility count and candidate ranking.",
                priority="high",
                difficulty="Intermediate",
                action_url="/student/roadmap",
                reason="Required by hiring partners targeting your department."
            ))

        if insight.missing_projects:
            gemini_recs.append(AIRecommendation(
                student_id=student_id,
                category="project",
                title=f"Build: {insight.missing_projects[0]}",
                description="Build a production-grade portfolio project to showcase on GitHub and resume.",
                priority="high",
                difficulty="Intermediate",
                action_url="/student/roadmap",
                reason="Adding technical projects boosts your Verification Score by up to +20 points."
            ))

        gemini_recs.append(AIRecommendation(
            student_id=student_id,
            category="practice_test",
            title="Complete Full-Stack Technical Practice Assessment",
            description="Take the benchmark practice assessment to evaluate DSA, System Design, and Database concepts.",
            priority="medium",
            difficulty="Intermediate",
            action_url="/student/tests",
            reason="Assessment accuracy counts for 20% of your total Candidate Verification Score."
        ))

    for r in gemini_recs:
        db.add(r)

    db.commit()


def ask_career_coach(db: Session, student_id: int, query: str) -> Dict[str, Any]:
    """
    RAG Grounded AI Coach response generator powered by Google Gemini AI.
    Queries live student database context and passes it to Gemini AI for natural language synthesis.
    """
    student = db.query(Student).filter(Student.id == student_id).first()
    if not student:
        return {
            "query": query,
            "answer": "Student profile record not found.",
            "grounded_context": {},
            "suggested_actions": []
        }

    insight = db.query(CareerInsight).filter(CareerInsight.student_id == student_id).first()
    if not insight:
        insight = analyze_student_profile(db, student_id)

    verification_score = db.query(VerificationScore).filter(VerificationScore.student_id == student_id).first()
    v_score = verification_score.overall_score if verification_score else 50.0

    skills = db.query(Skill).filter(Skill.student_id == student_id).all()
    skill_names = [s.name for s in skills]

    projects = db.query(Project).filter(Project.student_id == student_id).all()
    project_titles = [p.title for p in projects]

    active_resume = db.query(Resume).filter(Resume.student_id == student_id, Resume.is_active == True).first()

    # Construct Gemini AI RAG Context Prompt
    prompt = f"""
You are the TalentMatrix AI Career Coach for candidate {student.full_name}.
Here is the candidate's exact live database profile:
- Candidate Name: {student.full_name} ({student.enrollment_number})
- Academic Standing: {student.current_cgpa:.2f} CGPA, Course: {student.course or 'Computer Science'}
- Candidate Verification Score: {v_score:.1f} / 100 ({verification_score.badge if verification_score else 'Needs Work'})
  * Resume Quality Score: {verification_score.resume_quality_score if verification_score else 50:.1f} / 100
  * Profile Completion Score: {verification_score.profile_completion_score if verification_score else 50:.1f} / 100
  * Projects Score: {verification_score.project_quality_score if verification_score else 45:.1f} / 100
  * Skills Score: {verification_score.skills_score if verification_score else 50:.1f} / 100
  * Assessment Score: {verification_score.assessment_score if verification_score else 60:.1f} / 100
- Verified Skills: {', '.join(skill_names) if skill_names else 'None registered yet'}
- Projects: {', '.join(project_titles) if project_titles else 'None registered yet'}
- Active Resume Status: {active_resume.status if active_resume else 'No resume uploaded'}
- Eligible Placement Drives: {insight.placement_eligibility_count} companies
- Key Strengths: {', '.join(insight.strengths or [])}
- Focus Areas: {', '.join(insight.weaknesses or [])}

Student Question: "{query}"

Provide a natural, highly encouraging, action-oriented answer in Markdown format. Cite exact scores and specific action steps.
"""

    answer = ""
    suggested_actions = ["Why is my score low?", "What should I learn next?", "Am I placement ready?"]

    try:
        ai_engine = get_ai_service()
        gemini_response = ai_engine.generate_text(
            prompt=prompt,
            system_instruction="You are an expert AI Career Coach for college placement students. Answer using the student's database facts."
        )
        if gemini_response and len(gemini_response.strip()) > 20:
            answer = gemini_response.strip()
    except Exception as e:
        print("Gemini AI API call fallback:", e)

    # Fallback to grounded rule engine if Gemini AI API key is not configured or offline
    if not answer:
        q_lower = query.lower()
        if "verification score" in q_lower or "score low" in q_lower or "verification" in q_lower:
            answer = (
                f"Your Candidate Verification Score is currently **{v_score:.1f} / 100** ({verification_score.badge if verification_score else 'Needs Work'}).\n\n"
                f"Here is your score breakdown:\n"
                f"• **Resume Quality (25%)**: {verification_score.resume_quality_score if verification_score else 50:.1f} / 100\n"
                f"• **Profile Completion (20%)**: {verification_score.profile_completion_score if verification_score else 50:.1f} / 100\n"
                f"• **Projects Score (20%)**: {verification_score.project_quality_score if verification_score else 45:.1f} / 100\n"
                f"• **Skills Score (15%)**: {verification_score.skills_score if verification_score else 50:.1f} / 100\n"
                f"• **Assessment Score (20%)**: {verification_score.assessment_score if verification_score else 60:.1f} / 100"
            )
            suggested_actions = ["Update Profile Details", "Upload New Resume Version", "Take Practice Assessment"]
        elif "learn next" in q_lower or "roadmap" in q_lower or "skill" in q_lower:
            gaps = ", ".join(insight.skill_gaps) if insight.skill_gaps else "SQL Optimization, React, and REST APIs"
            answer = f"Based on your database profile, focus on mastering **{gaps}** under the **Learning Roadmap** tab."
            suggested_actions = ["Open Learning Roadmap", "Start SQL Practice", "View Project Ideas"]
        else:
            answer = f"Hello {student.full_name}! I am your Gemini-powered AI Career Coach. Your current CGPA is {student.current_cgpa:.2f} and your Candidate Verification Score is {v_score:.1f}/100."

    return {
        "query": query,
        "answer": answer,
        "grounded_context": {
            "student_id": student.id,
            "full_name": student.full_name,
            "enrollment_number": student.enrollment_number,
            "cgpa": student.current_cgpa,
            "verification_score": v_score,
            "readiness_score": insight.career_readiness_score,
            "badge": insight.readiness_badge,
            "eligible_drives_count": insight.placement_eligibility_count
        },
        "suggested_actions": suggested_actions
    }
