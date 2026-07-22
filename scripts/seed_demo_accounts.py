import os
import sys

sys.path.append(os.path.abspath(os.path.join(os.path.dirname(__file__), "../backend")))
from app.database.connection import SessionLocal, engine, Base
from app.auth.security import hash_password
import app.models  # Register all models

from app.models.user import User
from app.models.institute import Institute, InstituteAdmin
from app.models.student import Student, Department
from app.models.workflow import VerificationScore, PlacementDrive

def seed():
    print("Creating tables if missing...")
    Base.metadata.create_all(bind=engine)
    
    db = SessionLocal()
    try:
        print("Seeding active test accounts for all roles...")

        # 1. Super Admin
        super_admin = db.query(User).filter(User.email == "admin@talentmatrix.com").first()
        if not super_admin:
            super_admin = User(email="admin@talentmatrix.com", password_hash=hash_password("admin123"), role="super_admin")
            db.add(super_admin)

        # 2. Institute & Institute Admin
        inst = db.query(Institute).filter(Institute.name == "Institute of Technology").first()
        if not inst:
            inst = Institute(name="Institute of Technology", domain="technology.edu", address="100 Innovation Way", code="TECH-01")
            db.add(inst)
            db.commit()
            db.refresh(inst)

        inst_user = db.query(User).filter(User.email == "inst_admin@technology.edu").first()
        if not inst_user:
            inst_user = User(email="inst_admin@technology.edu", password_hash=hash_password("admin123"), role="institute_admin")
            db.add(inst_user)
            db.commit()
            db.refresh(inst_user)

            admin_profile = InstituteAdmin(
                user_id=inst_user.id,
                institute_id=inst.id,
                full_name="Dr. Richard Feynman",
                designation="Dean of Academic Affairs",
                employee_id="EMP-1001"
            )
            db.add(admin_profile)

        # 3. Department
        dept = db.query(Department).filter(Department.institute_id == inst.id).first()
        if not dept:
            dept = Department(institute_id=inst.id, name="Computer Science & Engineering")
            db.add(dept)
            db.commit()
            db.refresh(dept)

        # 4. Student Candidate
        student_user = db.query(User).filter(User.email == "student1@technology.edu").first()
        if not student_user:
            student_user = User(email="student1@technology.edu", password_hash=hash_password("password123"), role="student")
            db.add(student_user)
            db.commit()
            db.refresh(student_user)

            student = Student(
                user_id=student_user.id,
                institute_id=inst.id,
                department_id=dept.id,
                enrollment_number="EN101",
                student_id_number="STU-2026-01",
                full_name="Albert Einstein",
                current_cgpa=8.9,
                course="B.Tech Computer Science",
                semester="6th Semester",
                graduation_year=2026,
                dob="2002-03-14",
                gender="Male",
                city="Tech City",
                state="California",
                country="United States",
                profile_status="approved",
                is_active=True
            )
            db.add(student)
            db.commit()
            db.refresh(student)

            # Seed Verification Score
            score = VerificationScore(
                student_id=student.id,
                overall_score=88.5,
                confidence_score=96.0,
                resume_quality_score=85.0,
                profile_completion_score=95.0,
                assessment_score=88.0,
                project_quality_score=85.0,
                readiness_status="High",
                badge="Gold"
            )
            db.add(score)

        db.commit()
        print("Demo accounts created successfully!")

    except Exception as e:
        print(f"Error seeding accounts: {e}")
        db.rollback()
    finally:
        db.close()

if __name__ == "__main__":
    seed()
