import json
import logging
from typing import Dict, Any, List, Optional
from sqlalchemy.orm import Session
from sqlalchemy import func
from datetime import datetime, timezone

from app.models.company import JobPost, JobApplication, AICandidateMatch
from app.models.student import Student, Skill
from app.models.resume import Resume
from app.models.workflow import VerificationScore
from app.models.assessment import Score
from app.services.ai_service import get_ai_service

logger = logging.getLogger(__name__)


def rank_candidates_for_job(db: Session, job_post_id: int) -> List[Dict[str, Any]]:
    """
    Uses Gemini AI to analyze each applicant's profile against job requirements 
    and produces normalized match scores (0-100).
    """
    job = db.query(JobPost).filter(JobPost.id == job_post_id).first()
    if not job:
        return []

    applications = db.query(JobApplication).filter(
        JobApplication.job_post_id == job_post_id
    ).all()

    if not applications:
        return []

    results = []
    
    for app in applications:
        student = db.query(Student).filter(Student.id == app.student_id).first()
        if not student:
            continue
        
        try:
            match_data = generate_match_breakdown(db, student, job)
            
            # Save/update AI match record
            existing = db.query(AICandidateMatch).filter(
                AICandidateMatch.job_post_id == job_post_id,
                AICandidateMatch.student_id == student.id
            ).first()
            
            if existing:
                existing.overall_score = match_data["overall_score"]
                existing.skill_match_score = match_data["skill_match_score"]
                existing.experience_score = match_data["experience_score"]
                existing.education_score = match_data["education_score"]
                existing.resume_quality_score = match_data["resume_quality_score"]
                existing.cgpa_score = match_data["cgpa_score"]
                existing.breakdown = match_data.get("breakdown")
                existing.recommendation = match_data["recommendation"]
                existing.generated_at = datetime.now(timezone.utc)
            else:
                ai_match = AICandidateMatch(
                    job_post_id=job_post_id,
                    student_id=student.id,
                    overall_score=match_data["overall_score"],
                    skill_match_score=match_data["skill_match_score"],
                    experience_score=match_data["experience_score"],
                    education_score=match_data["education_score"],
                    resume_quality_score=match_data["resume_quality_score"],
                    cgpa_score=match_data["cgpa_score"],
                    breakdown=match_data.get("breakdown"),
                    recommendation=match_data["recommendation"],
                )
                db.add(ai_match)
            
            # Update application's AI score
            app.ai_match_score = match_data["overall_score"]
            db.commit()
            
            results.append({
                "student_id": student.id,
                "student_name": student.full_name,
                "enrollment_number": student.enrollment_number,
                "branch": student.branch,
                "cgpa": student.current_cgpa,
                **match_data
            })
        except Exception as e:
            logger.error(f"AI ranking failed for student {student.id}: {e}")
            # Fallback: compute a basic algorithmic score
            fallback = compute_algorithmic_score(db, student, job)
            app.ai_match_score = fallback["overall_score"]
            db.commit()
            results.append({
                "student_id": student.id,
                "student_name": student.full_name,
                "enrollment_number": student.enrollment_number,
                "branch": student.branch,
                "cgpa": student.current_cgpa,
                **fallback
            })

    # Sort by overall score descending
    results.sort(key=lambda x: x["overall_score"], reverse=True)
    return results


def generate_match_breakdown(db: Session, student: Student, job: JobPost) -> Dict[str, Any]:
    """
    Uses Gemini AI to produce a detailed skill-by-skill match analysis.
    """
    # Gather student data
    skills = db.query(Skill).filter(Skill.student_id == student.id).all()
    skill_names = [s.name for s in skills]
    
    # Get resume text
    resume = db.query(Resume).filter(Resume.student_id == student.id).order_by(Resume.id.desc()).first()
    resume_text = ""
    if resume:
        resume_text = getattr(resume, 'extracted_text', '') or getattr(resume, 'parsed_content', '') or ""

    # Get verification score
    vscore = db.query(VerificationScore).filter(VerificationScore.student_id == student.id).first()
    verification_score = vscore.overall_score if vscore else 0

    # Get assessment scores
    scores = db.query(Score).filter(Score.student_id == student.id).all()
    avg_assessment = sum(getattr(s, 'marks_obtained', getattr(s, 'score', 0)) for s in scores) / len(scores) if scores else 0

    # Build AI prompt
    prompt = f"""Analyze the candidate-job match and return a JSON object with these exact fields:
    
Job Requirements:
- Title: {job.title}
- Department: {job.department or 'General'}
- Skills Required: {json.dumps(job.skills_required or [])}
- Min CGPA: {job.min_cgpa}
- Min Experience: {job.min_experience_years} years
- Role Type: {job.role_type}
- Location: {job.location or 'Any'}
- Eligible Branches: {json.dumps(job.eligible_branches or [])}

Candidate Profile:
- Name: {student.full_name}
- Branch: {student.branch or 'N/A'}
- CGPA: {student.current_cgpa}
- Passing Year: {student.passing_year}
- Skills: {json.dumps(skill_names)}
- Verification Score: {verification_score}/100
- Average Assessment Score: {round(avg_assessment, 1)}
- Resume Summary (first 500 chars): {resume_text[:500]}
- Projects: {len(student.projects) if hasattr(student, 'projects') and student.projects else 0}
- Certifications: {json.dumps(student.certifications or [])}
- Internships: {json.dumps(student.internship_details or [])}

Return ONLY valid JSON with these fields (all scores 0-100):
{{
    "overall_score": <float>,
    "skill_match_score": <float>,
    "experience_score": <float>,
    "education_score": <float>,
    "resume_quality_score": <float>,
    "cgpa_score": <float>,
    "recommendation": "<Strong Match|Good Fit|Moderate|Weak Match>",
    "breakdown": {{
        "matched_skills": [<list of matching skills>],
        "missing_skills": [<list of missing required skills>],
        "strengths": [<list of candidate strengths>],
        "improvement_areas": [<list of areas for improvement>],
        "notes": "<brief analysis summary>"
    }}
}}"""

    try:
        ai_service = get_ai_service()
        response_text = ai_service.generate_text(
            prompt=prompt,
            system_instruction="You are an AI recruitment analyst. Analyze candidate-job fit and return ONLY valid JSON. No markdown, no code blocks."
        )
        
        # Clean and parse response
        cleaned = response_text.strip()
        if cleaned.startswith("```json"):
            cleaned = cleaned[7:]
        elif cleaned.startswith("```"):
            cleaned = cleaned[3:]
        if cleaned.endswith("```"):
            cleaned = cleaned[:-3]
        cleaned = cleaned.strip()
        
        result = json.loads(cleaned)
        
        # Ensure all required fields
        return {
            "overall_score": float(result.get("overall_score", 50)),
            "skill_match_score": float(result.get("skill_match_score", 50)),
            "experience_score": float(result.get("experience_score", 50)),
            "education_score": float(result.get("education_score", 50)),
            "resume_quality_score": float(result.get("resume_quality_score", 50)),
            "cgpa_score": float(result.get("cgpa_score", 50)),
            "recommendation": result.get("recommendation", "Moderate"),
            "breakdown": result.get("breakdown", {}),
        }
    except Exception as e:
        logger.warning(f"AI match generation failed, using algorithmic fallback: {e}")
        return compute_algorithmic_score(db, student, job)


def compute_algorithmic_score(db: Session, student: Student, job: JobPost) -> Dict[str, Any]:
    """
    Fallback algorithmic scoring when AI is unavailable.
    """
    # CGPA score (0-100)
    cgpa_score = min((student.current_cgpa / 10.0) * 100, 100) if student.current_cgpa else 30

    # Skill match score
    student_skills = db.query(Skill).filter(Skill.student_id == student.id).all()
    student_skill_names = set(s.name.lower() for s in student_skills)
    required_skills = set(s.lower() for s in (job.skills_required or []))
    
    if required_skills:
        matched = student_skill_names & required_skills
        skill_score = (len(matched) / len(required_skills)) * 100
    else:
        skill_score = 60  # No requirements = neutral

    # Branch eligibility
    education_score = 70  # Default
    if job.eligible_branches and student.branch:
        if student.branch.upper() in [b.upper() for b in job.eligible_branches]:
            education_score = 90
        else:
            education_score = 40

    # CGPA requirement
    if job.min_cgpa and student.current_cgpa:
        if student.current_cgpa >= job.min_cgpa:
            cgpa_score = min(cgpa_score + 10, 100)
        else:
            cgpa_score = max(cgpa_score - 20, 10)

    # Resume quality from verification score
    vscore = db.query(VerificationScore).filter(VerificationScore.student_id == student.id).first()
    resume_quality = vscore.resume_quality_score if vscore else 40

    # Experience estimation
    experience_score = 50  # Base
    if student.internship_details:
        experience_score = min(50 + len(student.internship_details) * 15, 95)

    # Overall weighted score
    overall = (
        skill_score * 0.30 +
        cgpa_score * 0.15 +
        education_score * 0.15 +
        resume_quality * 0.20 +
        experience_score * 0.20
    )

    # Determine recommendation
    if overall >= 80:
        recommendation = "Strong Match"
    elif overall >= 65:
        recommendation = "Good Fit"
    elif overall >= 45:
        recommendation = "Moderate"
    else:
        recommendation = "Weak Match"

    matched_skills = list(student_skill_names & required_skills) if required_skills else []
    missing_skills = list(required_skills - student_skill_names) if required_skills else []

    return {
        "overall_score": round(overall, 1),
        "skill_match_score": round(skill_score, 1),
        "experience_score": round(experience_score, 1),
        "education_score": round(education_score, 1),
        "resume_quality_score": round(resume_quality, 1),
        "cgpa_score": round(cgpa_score, 1),
        "recommendation": recommendation,
        "breakdown": {
            "matched_skills": matched_skills,
            "missing_skills": missing_skills,
            "strengths": [],
            "improvement_areas": [],
            "notes": "Algorithmic scoring used (AI service unavailable)",
        },
    }


def auto_screen_applications(db: Session, job_post_id: int, threshold: float = 60.0) -> Dict[str, Any]:
    """
    Bulk AI screening that auto-advances candidates above threshold to 'screening' stage.
    """
    # First ensure all candidates have AI scores
    ranked = rank_candidates_for_job(db, job_post_id)
    
    auto_screened = 0
    for candidate in ranked:
        if candidate["overall_score"] >= threshold:
            app = db.query(JobApplication).filter(
                JobApplication.job_post_id == job_post_id,
                JobApplication.student_id == candidate["student_id"],
                JobApplication.current_stage == "applied"
            ).first()
            
            if app:
                app.current_stage = "screening"
                app.updated_at = datetime.now(timezone.utc)
                
                # Create pipeline stage record
                stage = HiringPipelineStage(
                    application_id=app.id,
                    stage_name="screening",
                    stage_order=1,
                    status="passed",
                    feedback=f"Auto-screened by AI (Score: {candidate['overall_score']})",
                    completed_at=datetime.now(timezone.utc),
                )
                db.add(stage)
                auto_screened += 1
    
    db.commit()
    
    return {
        "total_candidates": len(ranked),
        "auto_screened": auto_screened,
        "threshold_used": threshold,
    }


def generate_ai_company_registration_code(target_company: Optional[str] = None) -> str:
    """
    Uses Gemini AI to generate a memorable, unique, professional one-time company registration code.
    Format: TM-<BRAND_KEYWORD>-<4_DIGIT_NUM> (e.g. TM-NEXUS-8924, TM-APEX-7712)
    """
    import random
    import secrets

    prompt = f"""Generate a single, short, memorable, uppercase registration security code for a high-value enterprise recruiter/company on the TalentMatrix platform.
Target Company (optional): {target_company or 'General Partner'}

Rules:
1. Must start with prefix 'TM-'
2. Followed by a strong, elegant tech word (e.g. NEXUS, APEX, VERTEX, MATRIX, FORGE, VANGUARD, QUANTUM, TITAN, NOVA, PULSE)
3. Followed by a hyphen and a 4-digit number (e.g., 7892, 4109)
4. Example output format: TM-NEXUS-8924
5. Return ONLY the code string. No spaces, no markdown, no quote marks.
"""
    try:
        ai_service = get_ai_service()
        response = ai_service.generate_text(
            prompt=prompt,
            system_instruction="You are a security code generator for enterprise software. Return ONLY the code string."
        )
        code = response.strip().upper().replace("`", "").replace("'", "").replace('"', '').strip()
        if code.startswith("TM-") and len(code) >= 8:
            return code
    except Exception as e:
        logger.warning(f"Gemini AI code generation fallback used: {e}")
    
    # Fallback generator if AI service is unavailable
    words = ["NEXUS", "APEX", "VERTEX", "FORGE", "TITAN", "QUANTUM", "VANGUARD", "PULSE", "VECTOR", "PRIME"]
    word = random.choice(words)
    num = secrets.randbelow(9000) + 1000
    return f"TM-{word}-{num}"

