import sys
sys.path.append("backend")
from app.database.connection import engine
from sqlalchemy import text

def migrate():
    with engine.connect() as conn:
        print("Migrating PostgreSQL 'students' table with candidate fields...")
        conn.execute(text("ALTER TABLE students ADD COLUMN IF NOT EXISTS roll_number VARCHAR;"))
        conn.execute(text("ALTER TABLE students ADD COLUMN IF NOT EXISTS branch VARCHAR;"))
        conn.execute(text("ALTER TABLE students ADD COLUMN IF NOT EXISTS division VARCHAR;"))
        conn.execute(text("ALTER TABLE students ADD COLUMN IF NOT EXISTS passing_year INTEGER;"))
        conn.commit()
        print("SUCCESS! Added roll_number, branch, division, passing_year to PostgreSQL students table.")

if __name__ == "__main__":
    migrate()
