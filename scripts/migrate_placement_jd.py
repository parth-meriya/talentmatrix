import sys
import os
from sqlalchemy import text

sys.path.append(os.path.abspath(os.path.join(os.path.dirname(__file__), "..", "backend")))
from app.database.connection import engine

def migrate():
    print("Running DDL migration for placement_drives JD PDF fields...")
    with engine.connect() as conn:
        conn.execute(text("ALTER TABLE placement_drives ADD COLUMN IF NOT EXISTS jd_url VARCHAR;"))
        conn.execute(text("ALTER TABLE placement_drives ADD COLUMN IF NOT EXISTS jd_file_name VARCHAR;"))
        conn.commit()
    print("DDL Migration completed successfully!")

if __name__ == "__main__":
    migrate()
