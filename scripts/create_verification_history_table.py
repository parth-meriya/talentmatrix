import sys
import os
sys.path.append("backend")
from app.database.connection import engine
from sqlalchemy import text

ddl = """
CREATE TABLE IF NOT EXISTS verification_history (
    id SERIAL PRIMARY KEY,
    student_id INTEGER NOT NULL REFERENCES students(id) ON DELETE CASCADE,
    overall_score FLOAT DEFAULT 0.0,
    resume_quality_score FLOAT DEFAULT 0.0,
    profile_completion_score FLOAT DEFAULT 0.0,
    projects_score FLOAT DEFAULT 0.0,
    skills_score FLOAT DEFAULT 0.0,
    assessment_score FLOAT DEFAULT 0.0,
    badge VARCHAR,
    reason_event VARCHAR,
    recorded_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);
CREATE INDEX IF NOT EXISTS ix_verification_history_student_id ON verification_history(student_id);
"""

with engine.connect() as conn:
    conn.execute(text(ddl))
    conn.commit()
    print("SUCCESS! Created verification_history table in PostgreSQL DB.")
