from sqlalchemy.orm import Session
from app.repository.base import BaseRepository
from app.models.student import Student
from typing import Optional

class StudentRepository(BaseRepository[Student]):
    def __init__(self, db: Session):
        super().__init__(Student, db)

    def get_by_enrollment(self, enrollment_number: str) -> Optional[Student]:
        """
        Retrieves student profile by enrollment number criteria.
        """
        return self.db.query(Student).filter(Student.enrollment_number == enrollment_number).first()

    def get_by_user_id(self, user_id: int) -> Optional[Student]:
        """
        Retrieves student profile by associated user ID.
        """
        return self.db.query(Student).filter(Student.user_id == user_id).first()
