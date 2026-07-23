import sys
import os
from sqlalchemy import text

sys.path.append(os.path.abspath(os.path.join(os.path.dirname(__file__), "..", "backend")))
from app.database.connection import engine

def migrate():
    print("Running DDL migration for placement_applications...")
    with engine.connect() as conn:
        conn.execute(text("ALTER TABLE placement_applications ADD COLUMN IF NOT EXISTS resume_id INTEGER REFERENCES resumes(id) ON DELETE SET NULL;"))
        conn.commit()
    print("DDL Migration completed successfully!")

if __name__ == "__main__":
    migrate()
