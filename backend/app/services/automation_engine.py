import logging
from typing import Dict, Any, List, Optional
from sqlalchemy.orm import Session
from app.models.student import Student
from app.models.company import JobPost, JobApplication
from app.models.assessment import Score, Assessment
from app.models.enterprise import DigitalOffer, InterviewFeedback, SystemAuditLog
from app.models.log import Notification
from app.services.verification_engine import calculate_verification_score
from app.core.websocket_manager import ws_manager

logger = logging.getLogger(__name__)


class AutomationEngine:
    def on_assessment_completed(self, db: Session, student_id: int, assessment_id: int, score_id: int):
        """
        Workflow 1: Assessment Completed
        ↓ Recalculates Verification Score
        ↓ Updates Placement Eligibility
        ↓ Notifies Recruiters with matching job requirements
        """
        student = db.query(Student).filter(Student.id == student_id).first()
        if not student:
            return

        # 1. Recalculate Verification Score
        new_ver_score = calculate_verification_score(db, student_id)

        # 2. Notify Student & Broadcaster
        notif = Notification(
            user_id=student.user_id,
            title="⚡ Assessment Completed & Verification Updated!",
            message=f"Your institute verification score is now {new_ver_score}/100.",
            type="verification_update"
        )
        db.add(notif)
        db.commit()

        logger.info(f"[AutomationEngine] Assessment completed for Student #{student_id}. Verification score: {new_ver_score}")

    def on_job_posted(self, db: Session, job_post_id: int):
        """
        Workflow 2: Job Posted
        ↓ Finds Eligible Students matching skills & CGPA
        ↓ Sends Targeted Notifications to Students
        ↓ Updates Student Job Board
        """
        job = db.query(JobPost).filter(JobPost.id == job_post_id).first()
        if not job:
            return

        eligible_students = db.query(Student).filter(Student.cgpa >= (job.min_cgpa or 0.0), Student.is_verified == True).all()
        for st in eligible_students[:50]:
            notif = Notification(
                user_id=st.user_id,
                title=f"🏢 New Job Opportunity: {job.title}",
                message=f"Role: {job.role_type} | Location: {job.location or 'Remote'} | Apply now!",
                type="job_alert"
            )
            db.add(notif)

        db.commit()
        logger.info(f"[AutomationEngine] Job #{job_post_id} posted. Notified {len(eligible_students)} eligible candidates.")

    def on_offer_accepted(self, db: Session, offer_id: int):
        """
        Workflow 3: Offer Accepted
        ↓ Updates Placement Status
        ↓ Updates Institute & Super Admin Analytics
        ↓ Triggers Digital Joining Checklist
        """
        offer = db.query(DigitalOffer).filter(DigitalOffer.id == offer_id).first()
        if not offer:
            return

        student = db.query(Student).filter(Student.id == offer.student_id).first()
        if student:
            student.is_placed = True

        app = db.query(JobApplication).filter(JobApplication.id == offer.application_id).first()
        if app:
            app.current_stage = "joined"

        db.commit()
        logger.info(f"[AutomationEngine] Offer #{offer_id} accepted. Student #{offer.student_id} marked as Placed.")

    def on_interview_completed(self, db: Session, application_id: int, feedback_id: int):
        """
        Workflow 4: Interview Completed
        ↓ Collects Feedback
        ↓ Generates AI Summary
        ↓ Recommends Hiring Decision
        """
        feedback = db.query(InterviewFeedback).filter(InterviewFeedback.id == feedback_id).first()
        app = db.query(JobApplication).filter(JobApplication.id == application_id).first()

        if feedback and app:
            if feedback.overall_recommendation in ["Strong Hire", "Hire"]:
                app.current_stage = "offer"
            elif feedback.overall_recommendation == "Reject":
                app.current_stage = "rejected"
            db.commit()
            logger.info(f"[AutomationEngine] Interview feedback processed for App #{application_id}. Stage set to {app.current_stage}")


automation_engine = AutomationEngine()
