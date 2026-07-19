import os
import sys
from datetime import datetime, timezone, timedelta

# Dynamically append backend path relative to this script directory
sys.path.append(os.path.abspath(os.path.join(os.path.dirname(__file__), "../backend")))

from app.database.connection import SessionLocal, engine, Base
from app.auth.security import hash_password
from app.models.user import User
from app.models.institute import Institute, InstituteAdmin
from app.models.student import Student, Department, Project, Skill
from app.models.resume import Resume
from app.models.assessment import Assessment, Question, Option, Score
from app.models.log import Subscription

def seed():
    print("Initializing database tables...")
    import app.models
    Base.metadata.create_all(bind=engine)
    
    db = SessionLocal()
    try:
        # Check if already seeded
        existing = db.query(User).filter(User.email == "admin@talentmatrix.com").first()
        if existing:
            print("Database already seeded.")
            return

        print("Seeding Users...")
        # 1. Super Admin
        super_user = User(
            email="admin@talentmatrix.com",
            password_hash=hash_password("admin123"),
            role="super_admin"
        )
        db.add(super_user)

        # 2. Institute Admin User
        inst_user = User(
            email="inst_admin@technology.edu",
            password_hash=hash_password("admin123"),
            role="institute_admin"
        )
        db.add(inst_user)

        # 3. Students
        student_users = []
        for i in range(1, 6):
            u = User(
                email=f"student{i}@technology.edu",
                password_hash=hash_password("password123"),
                role="student"
            )
            db.add(u)
            student_users.append(u)

        db.commit()

        # Refresh
        db.refresh(super_user)
        db.refresh(inst_user)
        for u in student_users:
            db.refresh(u)

        print("Seeding Institutes...")
        tech_inst = Institute(
            name="Institute of Technology",
            domain="technology.edu",
            address="100 Innovation Way, Tech City",
            subscription_status="active"
        )
        db.add(tech_inst)
        db.commit()
        db.refresh(tech_inst)

        # Subscription
        sub = Subscription(
            institute_id=tech_inst.id,
            tier="pro",
            max_students=1000,
            end_date=datetime.now(timezone.utc) + timedelta(days=365)
        )
        db.add(sub)

        # Institute Admin profile
        admin_profile = InstituteAdmin(
            user_id=inst_user.id,
            institute_id=tech_inst.id,
            full_name="Dr. Richard Feynman"
        )
        db.add(admin_profile)

        # Department
        dept = Department(
            institute_id=tech_inst.id,
            name="Computer Science & Engineering"
        )
        db.add(dept)
        db.commit()
        db.refresh(dept)

        print("Seeding Students...")
        students = []
        names = ["Albert Einstein", "Marie Curie", "Isaac Newton", "Ada Lovelace", "Alan Turing"]
        for idx, u in enumerate(student_users):
            s = Student(
                user_id=u.id,
                institute_id=tech_inst.id,
                department_id=dept.id,
                enrollment_number=f"EN10{idx+1}",
                full_name=names[idx],
                current_cgpa=8.5 + (idx * 0.3)
            )
            db.add(s)
            db.flush()
            students.append(s)
            
            # Seed project
            p = Project(
                student_id=s.id,
                title="Quantum Compiler Simulator" if idx % 2 == 0 else "Autonomous Robot Navigation",
                description="Final year thesis project modeling core optimization vectors."
            )
            db.add(p)

            # Seed skills
            s1 = Skill(student_id=s.id, name="Python", proficiency="expert")
            s2 = Skill(student_id=s.id, name="Data Structures", proficiency="intermediate")
            db.add(s1)
            db.add(s2)

        db.commit()

        print("Seeding Assessments...")
        test = Assessment(
            institute_id=tech_inst.id,
            title="Data Structures & Algorithms Placement Test",
            description="Core assessment covering arrays, binary search trees, and dynamic programming.",
            time_limit=45,
            is_published=True
        )
        db.add(test)
        db.commit()
        db.refresh(test)

        # Add questions
        q1 = Question(
            assessment_id=test.id,
            question_text="What is the worst-case time complexity of lookup in a balanced binary search tree?",
            points=5,
            question_type="mcq"
        )
        q2 = Question(
            assessment_id=test.id,
            question_text="Which dynamic programming technique is top-down?",
            points=5,
            question_type="mcq"
        )
        db.add(q1)
        db.add(q2)
        db.commit()
        db.refresh(q1)
        db.refresh(q2)

        # Options for Q1
        op1 = Option(question_id=q1.id, option_text="O(1)", is_correct=False)
        op2 = Option(question_id=q1.id, option_text="O(log n)", is_correct=True)
        op3 = Option(question_id=q1.id, option_text="O(n)", is_correct=False)
        db.add_all([op1, op2, op3])

        # Options for Q2
        op4 = Option(question_id=q2.id, option_text="Memoization", is_correct=True)
        op5 = Option(question_id=q2.id, option_text="Tabulation", is_correct=False)
        db.add_all([op4, op5])
        db.commit()

        print("Seeding Scores...")
        # Simulate students attempting test
        for s in students:
            score = Score(
                student_id=s.id,
                assessment_id=test.id,
                marks_obtained=5.0 if s.enrollment_number == "EN101" else 10.0,
                max_marks=10.0
            )
            db.add(score)
        db.commit()

        print("Seeding Complete!")

    except Exception as e:
        print(f"Error seeding database: {e}")
        db.rollback()
    finally:
        db.close()

if __name__ == '__main__':
    seed()
