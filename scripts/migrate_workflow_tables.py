import os
import sys
from sqlalchemy import text

sys.path.append(os.path.abspath(os.path.join(os.path.dirname(__file__), "../backend")))
from app.database.connection import engine, Base
import app.models

def migrate():
    print("Creating new workflow tables in database...")
    Base.metadata.create_all(bind=engine)

    statements = [
        "ALTER TABLE students ADD COLUMN IF NOT EXISTS profile_status VARCHAR DEFAULT 'pending';",
        "ALTER TABLE students ADD COLUMN IF NOT EXISTS profile_rejection_reason TEXT;",
        "ALTER TABLE resumes ADD COLUMN IF NOT EXISTS status VARCHAR DEFAULT 'pending';",
        "ALTER TABLE resumes ADD COLUMN IF NOT EXISTS version_number INTEGER DEFAULT 1;",
        "ALTER TABLE resumes ADD COLUMN IF NOT EXISTS review_feedback TEXT;"
    ]

    with engine.begin() as conn:
        for stmt in statements:
            try:
                conn.execute(text(stmt))
                print(f"Executed DDL: {stmt}")
            except Exception as e:
                print(f"DDL Notice: {e}")

    print("\nWorkflow database migration completed successfully!")

if __name__ == "__main__":
    migrate()
