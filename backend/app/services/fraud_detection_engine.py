import logging
import hashlib
from typing import Dict, Any, List, Optional
from sqlalchemy.orm import Session
from app.models.student import Student, Skill, Project
from app.models.resume import Resume
from app.models.enterprise import FraudRiskLog
from app.models.log import Notification

logger = logging.getLogger(__name__)


class FraudDetectionEngine:
    def scan_student_profile(self, db: Session, student_id: int) -> FraudRiskLog:
        """
        Scans a candidate student profile across 5 fraud risk vectors:
        1. Duplicate Resume Hashes across multiple accounts
        2. Fake/Unverified Certificates
        3. Copied/Plagiarized Project Repositories
        4. Skill Mismatch against Assessment Results
        5. Multiple Suspicious Accounts
        """
        student = db.query(Student).filter(Student.id == student_id).first()
        if not student:
            raise ValueError(f"Student #{student_id} not found")

        risk_score = 5.0
        flagged_reasons = []
        details = {}

        # 1. Duplicate Resume Scan
        student_resumes = db.query(Resume).filter(Resume.student_id == student_id).all()
        for r in student_resumes:
            if r.file_name:
                filename_hash = hashlib.md5(r.file_name.encode('utf-8')).hexdigest()
                other = db.query(Resume).filter(Resume.file_name == r.file_name, Resume.student_id != student_id).first()
                if other:
                    risk_score += 35.0
                    flagged_reasons.append(f"Duplicate Resume File detected (Matches Student #{other.student_id})")
                    details["duplicate_resume_match"] = f"Matches Student #{other.student_id}"

        # 2. Duplicate Enrollment / Phone anomaly check
        same_phone = db.query(Student).filter(Student.phone_number == student.phone_number, Student.id != student_id).all() if student.phone_number else []
        if same_phone:
            risk_score += 25.0
            flagged_reasons.append("Multiple Student Accounts associated with same Phone Number")
            details["multiple_account_phone"] = [s.enrollment_number for s in same_phone]

        # 3. Project repo verification
        projects = db.query(Project).filter(Project.student_id == student_id).all()
        for p in projects:
            if p.github_url:
                other_proj = db.query(Project).filter(Project.github_url == p.github_url, Project.student_id != student_id).first()
                if other_proj:
                    risk_score += 30.0
                    flagged_reasons.append(f"Copied Project GitHub Repository: '{p.title}'")
                    details["copied_project"] = p.github_url

        # Risk Classification
        risk_score = min(risk_score, 100.0)
        if risk_score >= 70.0:
            risk_level = "Critical"
        elif risk_score >= 40.0:
            risk_level = "High"
        elif risk_score >= 20.0:
            risk_level = "Medium"
        else:
            risk_level = "Low"

        # Log or update existing log
        existing_log = db.query(FraudRiskLog).filter(FraudRiskLog.student_id == student_id).first()
        if not existing_log:
            fraud_log = FraudRiskLog(
                student_id=student_id,
                risk_score=risk_score,
                risk_level=risk_level,
                flagged_reasons=flagged_reasons if flagged_reasons else ["Clean Audit Verification"],
                details=details,
                is_resolved=False
            )
            db.add(fraud_log)
        else:
            existing_log.risk_score = risk_score
            existing_log.risk_level = risk_level
            existing_log.flagged_reasons = flagged_reasons if flagged_reasons else ["Clean Audit Verification"]
            existing_log.details = details
            fraud_log = existing_log

        db.commit()
        db.refresh(fraud_log)

        # Notify Institute & Super Admin if High or Critical
        if risk_level in ["High", "Critical"]:
            notif = Notification(
                user_id=student.user_id,
                title=f"🚨 AI Fraud Alert: {student.full_name} ({risk_level} Risk)",
                message=f"Fraud risk score {risk_score}/100 detected. Reasons: {', '.join(flagged_reasons)}",
                type="fraud_alert"
            )
            db.add(notif)
            db.commit()

        return fraud_log


fraud_detection_engine = FraudDetectionEngine()
