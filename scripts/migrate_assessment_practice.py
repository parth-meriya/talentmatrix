import sys
import os
from sqlalchemy import text

sys.path.append(os.path.abspath(os.path.join(os.path.dirname(__file__), "..", "backend")))
from app.database.connection import engine

def migrate():
    print("Running DDL migration for assessments practice & cutoff...")
    with engine.connect() as conn:
        conn.execute(text("ALTER TABLE assessments ADD COLUMN IF NOT EXISTS is_practice BOOLEAN DEFAULT FALSE;"))
        conn.execute(text("ALTER TABLE assessments ADD COLUMN IF NOT EXISTS pass_cutoff_percentage DOUBLE PRECISION DEFAULT 60.0;"))
        conn.commit()
    print("DDL Migration completed successfully!")

if __name__ == "__main__":
    migrate()
