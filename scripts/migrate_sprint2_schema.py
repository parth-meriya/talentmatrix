import sys
import os
sys.path.append(os.path.abspath(os.path.join(os.path.dirname(__file__), "..", "backend")))
from app.database.connection import engine
from sqlalchemy import text

def run_migration():
    print("Migrating PostgreSQL Database for Sprint 2 Assessment & Placement Management...")
    with engine.connect() as conn:
        trans = conn.begin()
        try:
            # 1. Update assessments table
            conn.execute(text("ALTER TABLE assessments ADD COLUMN IF NOT EXISTS category VARCHAR DEFAULT 'Technical'"))
            conn.execute(text("ALTER TABLE assessments ADD COLUMN IF NOT EXISTS department VARCHAR DEFAULT NULL"))
            conn.execute(text("ALTER TABLE assessments ADD COLUMN IF NOT EXISTS semester INT DEFAULT NULL"))
            conn.execute(text("ALTER TABLE assessments ADD COLUMN IF NOT EXISTS instructions TEXT DEFAULT NULL"))
            conn.execute(text("ALTER TABLE assessments ADD COLUMN IF NOT EXISTS negative_marking FLOAT DEFAULT 0.0"))
            conn.execute(text("ALTER TABLE assessments ADD COLUMN IF NOT EXISTS total_questions INT DEFAULT 0"))
            conn.execute(text("ALTER TABLE assessments ADD COLUMN IF NOT EXISTS shuffle_questions BOOLEAN DEFAULT FALSE"))
            conn.execute(text("ALTER TABLE assessments ADD COLUMN IF NOT EXISTS shuffle_options BOOLEAN DEFAULT FALSE"))
            conn.execute(text("ALTER TABLE assessments ADD COLUMN IF NOT EXISTS is_draft BOOLEAN DEFAULT FALSE"))
            conn.execute(text("ALTER TABLE assessments ADD COLUMN IF NOT EXISTS is_archived BOOLEAN DEFAULT FALSE"))
            
            # 2. Update questions table
            conn.execute(text("ALTER TABLE questions ADD COLUMN IF NOT EXISTS category VARCHAR DEFAULT 'General'"))
            conn.execute(text("ALTER TABLE questions ADD COLUMN IF NOT EXISTS difficulty VARCHAR DEFAULT 'Medium'"))
            conn.execute(text("ALTER TABLE questions ADD COLUMN IF NOT EXISTS explanation TEXT DEFAULT NULL"))
            conn.execute(text("ALTER TABLE questions ADD COLUMN IF NOT EXISTS negative_marks FLOAT DEFAULT 0.0"))
            conn.execute(text("ALTER TABLE questions ADD COLUMN IF NOT EXISTS tags JSON DEFAULT NULL"))

            # 3. Update scores table
            conn.execute(text("ALTER TABLE scores ADD COLUMN IF NOT EXISTS time_taken_seconds INT DEFAULT 0"))
            conn.execute(text("ALTER TABLE scores ADD COLUMN IF NOT EXISTS correct_answers INT DEFAULT 0"))
            conn.execute(text("ALTER TABLE scores ADD COLUMN IF NOT EXISTS wrong_answers INT DEFAULT 0"))
            conn.execute(text("ALTER TABLE scores ADD COLUMN IF NOT EXISTS skipped_questions INT DEFAULT 0"))
            conn.execute(text("ALTER TABLE scores ADD COLUMN IF NOT EXISTS accuracy_percentage FLOAT DEFAULT 0.0"))
            conn.execute(text("ALTER TABLE scores ADD COLUMN IF NOT EXISTS rank INT DEFAULT 1"))
            conn.execute(text("ALTER TABLE scores ADD COLUMN IF NOT EXISTS percentile FLOAT DEFAULT 100.0"))

            # 4. Update placement_drives table
            conn.execute(text("ALTER TABLE placement_drives ADD COLUMN IF NOT EXISTS employment_type VARCHAR DEFAULT 'Full-Time'"))
            conn.execute(text("ALTER TABLE placement_drives ADD COLUMN IF NOT EXISTS min_assessment_score FLOAT DEFAULT 0.0"))
            conn.execute(text("ALTER TABLE placement_drives ADD COLUMN IF NOT EXISTS passing_year INT DEFAULT NULL"))
            conn.execute(text("ALTER TABLE placement_drives ADD COLUMN IF NOT EXISTS skills_required JSON DEFAULT NULL"))
            conn.execute(text("ALTER TABLE placement_drives ADD COLUMN IF NOT EXISTS interview_dates VARCHAR DEFAULT NULL"))
            conn.execute(text("ALTER TABLE placement_drives ADD COLUMN IF NOT EXISTS offer_details TEXT DEFAULT NULL"))
            conn.execute(text("ALTER TABLE placement_drives ADD COLUMN IF NOT EXISTS is_draft BOOLEAN DEFAULT FALSE"))
            conn.execute(text("ALTER TABLE placement_drives ADD COLUMN IF NOT EXISTS is_archived BOOLEAN DEFAULT FALSE"))

            # 5. Create interviews table if not exists
            conn.execute(text("""
                CREATE TABLE IF NOT EXISTS interviews (
                    id SERIAL PRIMARY KEY,
                    application_id INT REFERENCES placement_applications(id) ON DELETE CASCADE,
                    drive_id INT REFERENCES placement_drives(id) ON DELETE CASCADE,
                    student_id INT REFERENCES students(id) ON DELETE CASCADE,
                    interview_type VARCHAR DEFAULT 'Technical',
                    meeting_link VARCHAR DEFAULT NULL,
                    venue VARCHAR DEFAULT NULL,
                    scheduled_at TIMESTAMP WITH TIME ZONE,
                    instructions TEXT DEFAULT NULL,
                    status VARCHAR DEFAULT 'scheduled',
                    feedback_comments TEXT DEFAULT NULL,
                    created_at TIMESTAMP WITH TIME ZONE DEFAULT NOW()
                );
            """))

            # 6. Update placement_applications table
            conn.execute(text("ALTER TABLE placement_applications ADD COLUMN IF NOT EXISTS joining_date TIMESTAMP WITH TIME ZONE DEFAULT NULL"))
            conn.execute(text("ALTER TABLE placement_applications ADD COLUMN IF NOT EXISTS salary_offered FLOAT DEFAULT 0.0"))
            conn.execute(text("ALTER TABLE placement_applications ADD COLUMN IF NOT EXISTS offer_accepted_at TIMESTAMP WITH TIME ZONE DEFAULT NULL"))

            trans.commit()
            print("PostgreSQL Migration Completed Successfully!")
        except Exception as e:
            trans.rollback()
            print("Migration Error:", e)

if __name__ == "__main__":
    run_migration()
