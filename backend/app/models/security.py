from sqlalchemy import Column, Integer, String, Boolean, DateTime, JSON, ForeignKey, Text
from datetime import datetime, timezone
from app.database.connection import Base
from sqlalchemy.orm import relationship


class UserLoginSession(Base):
    """
    Session Tracking & Revocation for Concurrent Session Management.
    """
    __tablename__ = "user_login_sessions"

    id = Column(Integer, primary_key=True, index=True)
    user_id = Column(Integer, ForeignKey("users.id", ondelete="CASCADE"), index=True, nullable=False)
    session_token = Column(String, unique=True, index=True, nullable=False)
    refresh_token_hash = Column(String, nullable=True, index=True)
    ip_address = Column(String, nullable=True)
    user_agent = Column(String, nullable=True)
    device_info = Column(String, nullable=True)
    is_active = Column(Boolean, default=True, index=True)
    created_at = Column(DateTime, default=lambda: datetime.now(timezone.utc))
    last_activity = Column(DateTime, default=lambda: datetime.now(timezone.utc))
    expires_at = Column(DateTime, nullable=False)


class UserPasswordHistory(Base):
    """
    Stores previous password hashes to prevent password reuse.
    """
    __tablename__ = "user_password_histories"

    id = Column(Integer, primary_key=True, index=True)
    user_id = Column(Integer, ForeignKey("users.id", ondelete="CASCADE"), index=True, nullable=False)
    password_hash = Column(String, nullable=False)
    created_at = Column(DateTime, default=lambda: datetime.now(timezone.utc))


class SecurityAuditLog(Base):
    """
    Comprehensive Security Audit Log following OWASP & ISO 27001 guidelines.
    """
    __tablename__ = "security_audit_logs"

    id = Column(Integer, primary_key=True, index=True)
    timestamp = Column(DateTime, default=lambda: datetime.now(timezone.utc), index=True)
    user_id = Column(Integer, nullable=True, index=True)
    email = Column(String, nullable=True, index=True)
    role = Column(String, nullable=True)
    ip_address = Column(String, nullable=True)
    user_agent = Column(String, nullable=True)
    action = Column(String, nullable=False, index=True)  # LOGIN, LOGOUT, FAILED_LOGIN, PASSWORD_CHANGE, PASSWORD_RESET, ROLE_CHANGE, RESUME_UPLOAD, OFFER_ISSUE, FILE_UPLOAD
    outcome = Column(String, nullable=False)  # SUCCESS, FAILURE, BLOCKED
    details = Column(Text, nullable=True)
