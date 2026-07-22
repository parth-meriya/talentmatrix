import os
import sys
from sqlalchemy import text

sys.path.append(os.path.abspath(os.path.join(os.path.dirname(__file__), "../backend")))
from app.database.connection import engine

def migrate():
    print("Running database schema migration for new profile columns...")
    
    statements = [
        # Table: users
        "ALTER TABLE users ADD COLUMN IF NOT EXISTS username VARCHAR;",
        "ALTER TABLE users ADD COLUMN IF NOT EXISTS phone VARCHAR;",
        "ALTER TABLE users ADD COLUMN IF NOT EXISTS avatar_url VARCHAR;",
        "ALTER TABLE users ADD COLUMN IF NOT EXISTS cover_url VARCHAR;",
        "ALTER TABLE users ADD COLUMN IF NOT EXISTS two_factor_enabled BOOLEAN DEFAULT FALSE;",
        "ALTER TABLE users ADD COLUMN IF NOT EXISTS last_login TIMESTAMP WITH TIME ZONE;",
        "ALTER TABLE users ADD COLUMN IF NOT EXISTS notification_preferences JSON;",

        # Table: students
        "ALTER TABLE students ADD COLUMN IF NOT EXISTS student_id_number VARCHAR;",
        "ALTER TABLE students ADD COLUMN IF NOT EXISTS course VARCHAR;",
        "ALTER TABLE students ADD COLUMN IF NOT EXISTS semester VARCHAR;",
        "ALTER TABLE students ADD COLUMN IF NOT EXISTS graduation_year INTEGER;",
        "ALTER TABLE students ADD COLUMN IF NOT EXISTS dob VARCHAR;",
        "ALTER TABLE students ADD COLUMN IF NOT EXISTS gender VARCHAR;",
        "ALTER TABLE students ADD COLUMN IF NOT EXISTS address VARCHAR;",
        "ALTER TABLE students ADD COLUMN IF NOT EXISTS city VARCHAR;",
        "ALTER TABLE students ADD COLUMN IF NOT EXISTS state VARCHAR;",
        "ALTER TABLE students ADD COLUMN IF NOT EXISTS country VARCHAR;",
        "ALTER TABLE students ADD COLUMN IF NOT EXISTS linkedin_url VARCHAR;",
        "ALTER TABLE students ADD COLUMN IF NOT EXISTS github_url VARCHAR;",
        "ALTER TABLE students ADD COLUMN IF NOT EXISTS portfolio_url VARCHAR;",
        "ALTER TABLE students ADD COLUMN IF NOT EXISTS certifications JSON;",
        "ALTER TABLE students ADD COLUMN IF NOT EXISTS internship_details JSON;",

        # Table: institutes
        "ALTER TABLE institutes ADD COLUMN IF NOT EXISTS code VARCHAR;",
        "ALTER TABLE institutes ADD COLUMN IF NOT EXISTS logo_url VARCHAR;",
        "ALTER TABLE institutes ADD COLUMN IF NOT EXISTS website VARCHAR;",
        "ALTER TABLE institutes ADD COLUMN IF NOT EXISTS city VARCHAR;",
        "ALTER TABLE institutes ADD COLUMN IF NOT EXISTS state VARCHAR;",
        "ALTER TABLE institutes ADD COLUMN IF NOT EXISTS country VARCHAR;",

        # Table: institute_admins
        "ALTER TABLE institute_admins ADD COLUMN IF NOT EXISTS employee_id VARCHAR;",
        "ALTER TABLE institute_admins ADD COLUMN IF NOT EXISTS designation VARCHAR;",
        "ALTER TABLE institute_admins ADD COLUMN IF NOT EXISTS office_address VARCHAR;",
        "ALTER TABLE institute_admins ADD COLUMN IF NOT EXISTS phone VARCHAR;"
    ]

    with engine.begin() as conn:
        for stmt in statements:
            try:
                conn.execute(text(stmt))
                print(f"Executed: {stmt}")
            except Exception as e:
                print(f"Notice/Warning for '{stmt}': {e}")

    print("\nDatabase migration completed successfully!")

if __name__ == "__main__":
    migrate()
