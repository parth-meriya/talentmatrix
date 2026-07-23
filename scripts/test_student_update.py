import sys
import os
sys.path.append("backend")
from app.database.connection import engine
from sqlalchemy.orm import Session
from app.models.student import Student
from app.schemas.student import StudentUpdate
from app.api.institute import update_student_profile
from app.models.user import User

db = Session(bind=engine)
student = db.query(Student).first()
if student:
    user = db.query(User).filter(User.id == student.user_id).first()
    print("TESTING UPDATE FOR STUDENT:", student.full_name, "ID:", student.id)
    
    update_req = StudentUpdate(full_name=student.full_name, current_cgpa=8.85)
    res = update_student_profile(student.id, update_req, user, db)
    print("SUCCESS! UPDATE RESPONSE:", res)
else:
    print("No student record found to test.")
