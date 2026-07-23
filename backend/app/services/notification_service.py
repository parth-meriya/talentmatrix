from sqlalchemy.orm import Session
from app.models.log import Notification, ActivityLog

def notify_user(db: Session, user_id: int, title: str, message: str):
    """
    Helper to record in-app notifications for users in PostgreSQL.
    """
    try:
        notif = Notification(user_id=user_id, title=title, message=message)
        db.add(notif)
        db.commit()
    except Exception:
        db.rollback()


def log_activity(db: Session, user_id: int, action: str, details: str = None):
    """
    Helper to record user activity log entries in PostgreSQL.
    """
    try:
        log = ActivityLog(user_id=user_id, action=action, details=details or action)
        db.add(log)
        db.commit()
    except Exception:
        db.rollback()
