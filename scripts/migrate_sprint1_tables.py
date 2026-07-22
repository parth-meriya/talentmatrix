import os
import sys
from sqlalchemy import text

sys.path.append(os.path.abspath(os.path.join(os.path.dirname(__file__), "../backend")))
from app.database.connection import engine, Base
import app.models

def migrate():
    print("Migrating database for Sprint 1 Resume Management & Verification Engine...")
    Base.metadata.create_all(bind=engine)

    statements = [
        "ALTER TABLE resumes ADD COLUMN IF NOT EXISTS is_active BOOLEAN DEFAULT FALSE;",
        "ALTER TABLE resumes ADD COLUMN IF NOT EXISTS is_archived BOOLEAN DEFAULT FALSE;",
        "ALTER TABLE resumes ADD COLUMN IF NOT EXISTS file_hash VARCHAR;",
        "ALTER TABLE resumes ADD COLUMN IF NOT EXISTS review_rating FLOAT;",
        "ALTER TABLE resumes ADD COLUMN IF NOT EXISTS checklist JSON;",
        "ALTER TABLE verification_scores ADD COLUMN IF NOT EXISTS skills_score FLOAT DEFAULT 0.0;"
    ]

    with engine.begin() as conn:
        for stmt in statements:
            try:
                conn.execute(text(stmt))
                print(f"Executed DDL: {stmt}")
            except Exception as e:
                print(f"DDL Notice: {e}")

    print("\nSprint 1 database schema migration completed successfully!")

if __name__ == "__main__":
    migrate()
