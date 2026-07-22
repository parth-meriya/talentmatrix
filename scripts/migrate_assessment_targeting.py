import sys
import os
sys.path.append(os.path.abspath(os.path.join(os.path.dirname(__file__), "..", "backend")))

from sqlalchemy import text
from app.database.connection import engine

def migrate_targeting_columns():
    """
    Executes DDL statements on Neon PostgreSQL database to add target_type and target_student_ids columns.
    """
    with engine.connect() as conn:
        print("Migrating Postgres 'assessments' table schema...")
        
        # Add target_type column
        try:
            conn.execute(text("ALTER TABLE assessments ADD COLUMN IF NOT EXISTS target_type VARCHAR DEFAULT 'all';"))
            print("Successfully added 'target_type' column.")
        except Exception as e:
            print(f"Note (target_type): {e}")

        # Add target_student_ids column
        try:
            conn.execute(text("ALTER TABLE assessments ADD COLUMN IF NOT EXISTS target_student_ids JSON;"))
            print("Successfully added 'target_student_ids' column.")
        except Exception as e:
            print(f"Note (target_student_ids): {e}")

        conn.commit()
        print("Migration finished cleanly.")

if __name__ == "__main__":
    migrate_targeting_columns()
