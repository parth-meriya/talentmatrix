import sys
import os
sys.path.append(os.path.abspath(os.path.join(os.path.dirname(__file__), "..", "backend")))
from app.database.connection import engine
from sqlalchemy import text

with engine.connect() as conn:
    rows = conn.execute(text("SELECT id, company_name, jd_url, jd_file_name FROM placement_drives ORDER BY id DESC")).fetchall()
    print("PLACEMENT DRIVES ROWS:")
    for r in rows:
        print(dict(r._mapping))
