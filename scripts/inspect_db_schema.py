import sys
import os
sys.path.append(os.path.abspath(os.path.join(os.path.dirname(__file__), "..", "backend")))
from app.database.connection import engine
from sqlalchemy import inspect

ins = inspect(engine)
tables = ins.get_table_names()
print("DATABASE TABLES:", tables)

for t in ["assessments", "questions", "scores", "placement_drives", "placement_applications", "verification_scores"]:
    if t in tables:
        cols = [c["name"] for c in ins.get_columns(t)]
        print(f"\nTABLE '{t}' COLUMNS:", cols)
