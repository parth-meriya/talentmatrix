from sqlalchemy.orm import Session
from app.repository.base import BaseRepository
from app.models.user import User
from typing import Optional

class UserRepository(BaseRepository[User]):
    def __init__(self, db: Session):
        super().__init__(User, db)

    def get_by_email(self, email: str) -> Optional[User]:
        """
        Retrieves user instance by email criteria.
        """
        return self.db.query(User).filter(User.email == email).first()
