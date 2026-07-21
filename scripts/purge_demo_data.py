"""
TalentMatrix Database Purge Script
Removes ALL demo/fake data from the production Neon database.
Preserves table structure (schema) but deletes all rows.
After running, re-seed only a single super_admin account for first login.
"""
import os
import sys
sys.path.append(os.path.abspath(os.path.join(os.path.dirname(__file__), "../backend")))

from app.database.connection import SessionLocal, engine, Base
from app.auth.security import hash_password
from app.models.user import User
from app.models.institute import Institute, InstituteAdmin
from app.models.student import Student, Department, Project, Skill
from app.models.resume import Resume
from app.models.assessment import Assessment, Question, Option, Score
from app.models.log import Subscription

def purge_and_reset():
    db = SessionLocal()
    try:
        print("=" * 60)
        print("  TalentMatrix Database Purge")
        print("  WARNING: This deletes ALL data from ALL tables!")
        print("=" * 60)

        # Delete in correct order to respect foreign key constraints
        tables_in_order = [
            ("Scores", Score),
            ("Options", Option),
            ("Questions", Question),
            ("Assessments", Assessment),
            ("Resumes", Resume),
            ("Projects", Project),
            ("Skills", Skill),
            ("Students", Student),
            ("Departments", Department),
            ("Subscriptions", Subscription),
            ("Institute Admins", InstituteAdmin),
            ("Institutes", Institute),
            ("Users", User),
        ]

        for table_name, model in tables_in_order:
            count = db.query(model).count()
            db.query(model).delete()
            print(f"  Purged {table_name}: {count} rows deleted")

        db.commit()
        print("\n  All demo data purged successfully!\n")

        # Create a single super admin account for first login
        print("  Creating initial super admin account...")
        super_admin = User(
            email="admin@talentmatrix.com",
            password_hash=hash_password("admin123"),
            role="super_admin"
        )
        db.add(super_admin)
        db.commit()
        db.refresh(super_admin)

        print(f"  Super Admin created (ID: {super_admin.id})")
        print(f"    Email:    admin@talentmatrix.com")
        print(f"    Password: admin123")
        print(f"    Role:     super_admin")
        print("\n" + "=" * 60)
        print("  Database is now clean and ready for real data!")
        print("  Log in as super admin to create institutes & students.")
        print("=" * 60)

    except Exception as e:
        print(f"Error during purge: {e}")
        db.rollback()
    finally:
        db.close()

if __name__ == "__main__":
    confirm = input("Type 'YES' to confirm purging ALL demo data: ")
    if confirm.strip() == "YES":
        purge_and_reset()
    else:
        print("Aborted. No data was deleted.")
