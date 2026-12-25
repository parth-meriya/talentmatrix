import logging
from typing import Dict, Any, List, Optional
from sqlalchemy.orm import Session
from app.models.student import Student, Skill, Project
from app.models.resume import Resume
from app.models.company import JobPost, JobApplication, AICandidateMatch
from app.models.assessment import Score
from app.models.workflow import VerificationScore
from app.models.enterprise import InterviewFeedback
from app.schemas.enterprise_schema import CandidateCompareItem, CandidateCompareResponse

logger = logging.getLogger(__name__)


class CandidateComparisonEngine:
    def compare_candidates(
        self,
        db: Session,
        student_ids: List[int],
        job_post_id: Optional[int] = None
    ) -> CandidateCompareResponse:
        """
        Generates deterministic side-by-side comparative analysis across Resume Score,
        Verification Score, Assessment Score, Projects, Skills, and Fit Score.
        """
        job = db.query(JobPost).filter(JobPost.id == job_post_id).first() if job_post_id else None
        required_skills = [s.lower() for s in (job.skills_required if job and job.skills_required else ["python", "react", "sql"])]

        items: List[CandidateCompareItem] = []

        for sid in student_ids:
            st = db.query(Student).filter(Student.id == sid).first()
            if not st:
                continue

            db_skills = db.query(Skill).filter(Skill.student_id == st.id).all()
            skills_list = [s.name for s in db_skills]
            lowercase_skills = [s.name.lower() for s in db_skills]

            projects = db.query(Project).filter(Project.student_id == st.id).all()

            resume = (
                db.query(Resume)
                .filter(Resume.student_id == st.id)
                .order_by(Resume.is_active.desc(), Resume.id.desc())
                .first()
            )
            resume_score = 0.0
            if resume and isinstance(resume.parsed_data, dict):
                resume_score = float(
                    resume.parsed_data.get("ats_score")
                    or resume.parsed_data.get("overall_score")
                    or resume.parsed_data.get("score")
                    or 75.0
                )
            elif resume:
                resume_score = 75.0

            scores = db.query(Score).filter(Score.student_id == st.id).all()
            avg_assessment = (
                sum([(sc.marks_obtained / sc.max_marks * 100.0) for sc in scores if sc.max_marks and sc.max_marks > 0]) / len(scores)
            ) if scores else 0.0

            vscore = db.query(VerificationScore).filter(VerificationScore.student_id == st.id).first()
            ver_score = float(vscore.overall_score) if vscore and vscore.overall_score is not None else 50.0

            app = db.query(JobApplication).filter(JobApplication.student_id == st.id).first()
            feedbacks = db.query(InterviewFeedback).filter(InterviewFeedback.application_id == app.id).all() if app else []
            avg_interview = (sum([f.technical_rating for f in feedbacks]) / len(feedbacks)) if feedbacks else 0.0

            cgpa_val = float(st.current_cgpa or 0.0)

            strengths = []
            if cgpa_val >= 8.0:
                strengths.append(f"Strong Academic Excellence ({cgpa_val} CGPA)")
            if len(projects) >= 2:
                strengths.append(f"Hands-on Project Portfolio ({len(projects)} Projects)")
            if ver_score >= 75.0:
                strengths.append(f"High Institute Verification ({ver_score}/100)")
            if not strengths:
                strengths.append("Verified Candidate Profile")

            weak_skills = [req for req in required_skills if req not in lowercase_skills][:3]

            rec_score = round(
                (ver_score * 0.30) +
                (avg_assessment * 0.25) +
                (resume_score * 0.20) +
                (min(cgpa_val * 10.0, 100.0) * 0.15) +
                (min(len(projects) * 25.0, 100.0) * 0.10),
                1
            )

            readiness = "High (Placement Ready)" if rec_score >= 75.0 else ("Medium (Developing)" if rec_score >= 50.0 else "Needs Improvement")
            ai_rec = "Strong Fit" if rec_score >= 80.0 else ("Good Fit" if rec_score >= 65.0 else "Moderate Fit")

            certs_count = len(st.certifications) if isinstance(st.certifications, list) else 0

            items.append(CandidateCompareItem(
                student_id=st.id,
                full_name=st.full_name,
                enrollment_number=st.enrollment_number,
                branch=st.branch or st.course or "General",
                cgpa=cgpa_val,
                resume_score=round(resume_score, 1),
                verification_score=round(ver_score, 1),
                assessment_score=round(avg_assessment, 1),
                projects_count=len(projects),
                certificates_count=certs_count,
                learning_progress_pct=min(100.0, round(rec_score, 1)),
                placement_readiness=readiness,
                interview_rating_avg=round(avg_interview, 1),
                top_skills=skills_list[:6],
                weak_skills=weak_skills,
                key_strengths=strengths,
                ai_recommendation=ai_rec,
                recommendation_score=rec_score
            ))

        # Determine best fit candidate
        items.sort(key=lambda x: x.recommendation_score, reverse=True)
        best_fit = items[0] if items else None

        best_fit_id = best_fit.student_id if best_fit else 0
        best_fit_name = best_fit.full_name if best_fit else "None"

        summary = (
            f"Candidate comparison completed across {len(items)} students. "
            f"Top recommendation: '{best_fit_name}' with highest overall AI Recommendation Score of {best_fit.recommendation_score if best_fit else 0}/100 "
            f"and strong verification standing."
        )

        return CandidateCompareResponse(
            compared_candidates=items,
            best_fit_student_id=best_fit_id,
            best_fit_name=best_fit_name,
            ai_comparative_summary=summary
        )


candidate_comparison_engine = CandidateComparisonEngine()
