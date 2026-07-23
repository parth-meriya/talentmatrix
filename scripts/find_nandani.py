import sys
import os
sys.path.append(os.path.abspath(os.path.join(os.path.dirname(__file__), "..", "backend")))
from app.database.connection import engine
from sqlalchemy import text

with engine.connect() as conn:
    rows = conn.execute(text("SELECT id, student_id, file_name, file_url, created_at FROM resumes WHERE file_name LIKE '%Nandani%' OR file_url LIKE '%e2278098%'")).fetchall()
    print("MATCHING RESUME ROWS:")
    for r in rows:
        print(dict(r._mapping))

    all_resumes = conn.execute(text("SELECT id, student_id, file_name, file_url FROM resumes ORDER BY id DESC LIMIT 10")).fetchall()
    print("\nRECENT 10 RESUMES IN DB:")
    for r in all_resumes:
        print(dict(r._mapping))
