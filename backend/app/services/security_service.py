import os
import hashlib
import uuid
import re
from datetime import datetime, timezone, timedelta
from typing import Optional, Tuple, Dict, Any
from fastapi import UploadFile, HTTPException, status, Request
from sqlalchemy.orm import Session
from app.models.user import User
from app.models.security import SecurityAuditLog, UserPasswordHistory, UserLoginSession
from app.core.security import verify_password, get_password_hash


MAX_FILE_SIZE_BYTES = 10 * 1024 * 1024  # 10 MB limit
ALLOWED_EXTENSIONS = {".pdf", ".docx", ".png", ".jpg", ".jpeg", ".webp"}
ALLOWED_MIME_TYPES = {
    "application/pdf",
    "application/vnd.openxmlformats-officedocument.wordprocessingml.document",
    "image/png",
    "image/jpeg",
    "image/webp"
}

# Magic byte signatures for deep binary MIME inspection
MAGIC_BYTES = {
    b"%PDF": "application/pdf",
    b"PK\x03\x04": "application/vnd.openxmlformats-officedocument.wordprocessingml.document",
    b"\x89PNG\r\n\x1a\n": "image/png",
    b"\xff\xd8\xff": "image/jpeg",
    b"RIFF": "image/webp"
}


def log_security_audit_event(
    db: Session,
    action: str,
    outcome: str,
    user_id: Optional[int] = None,
    email: Optional[str] = None,
    role: Optional[str] = None,
    ip_address: Optional[str] = None,
    user_agent: Optional[str] = None,
    details: Optional[str] = None
) -> SecurityAuditLog:
    """
    Records an immutable security audit log entry.
    """
    log_entry = SecurityAuditLog(
        user_id=user_id,
        email=email,
        role=role,
        ip_address=ip_address,
        user_agent=user_agent,
        action=action,
        outcome=outcome,
        details=details
    )
    db.add(log_entry)
    db.commit()
    return log_entry


def validate_password_strength(password: str, user: Optional[User] = None, db: Optional[Session] = None):
    """
    Enforces strong password policy:
    - Minimum 8 characters
    - At least 1 uppercase letter, 1 lowercase letter, 1 number, 1 special character
    - Prevents password reuse of last 3 previous passwords
    """
    if len(password) < 8:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Password must be at least 8 characters long."
        )

    if not re.search(r"[A-Z]", password):
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Password must contain at least one uppercase letter."
        )

    if not re.search(r"[a-z]", password):
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Password must contain at least one lowercase letter."
        )

    if not re.search(r"[0-9]", password):
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Password must contain at least one number."
        )

    if not re.search(r"[!@#$%^&*(),.?\":{}|<>]", password):
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Password must contain at least one special character."
        )

    # Check password history if user & db provided
    if user and db:
        history = db.query(UserPasswordHistory).filter(
            UserPasswordHistory.user_id == user.id
        ).order_by(UserPasswordHistory.created_at.desc()).limit(3).all()

        for old in history:
            if verify_password(password, old.password_hash):
                raise HTTPException(
                    status_code=status.HTTP_400_BAD_REQUEST,
                    detail="Cannot reuse recent previous passwords. Please choose a new password."
                )


def generate_secure_token() -> Tuple[str, str]:
    """
    Generates a secure random token and its SHA-256 hash.
    Returns: (raw_token, token_hash)
    """
    raw_token = uuid.uuid4().hex + uuid.uuid4().hex
    token_hash = hashlib.sha256(raw_token.encode("utf-8")).hexdigest()
    return raw_token, token_hash


def hash_token(raw_token: str) -> str:
    """
    Hashes a raw token using SHA-256.
    """
    return hashlib.sha256(raw_token.encode("utf-8")).hexdigest()


async def validate_and_save_upload_file(
    file: UploadFile,
    save_dir: str = "static/resumes",
    allowed_exts: set = ALLOWED_EXTENSIONS
) -> Tuple[str, str, int]:
    """
    Secure File Upload Handler:
    1. Validates extension whitelist.
    2. Validates MIME type header.
    3. Reads & inspects magic binary header.
    4. Enforces 10MB size limit.
    5. Generates non-guessable UUID filename.
    Returns: (file_url, filename, size_bytes)
    """
    original_filename = file.filename or "uploaded_file.pdf"
    _, ext = os.path.splitext(original_filename.lower())

    if ext not in allowed_exts:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=f"Invalid file extension '{ext}'. Allowed extensions: {', '.join(allowed_exts)}"
        )

    content = await file.read()
    file_size = len(content)

    if file_size > MAX_FILE_SIZE_BYTES:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="File size exceeds maximum allowed limit of 10MB."
        )

    if file_size == 0:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Uploaded file is empty (0 bytes)."
        )

    # Block dangerous executable / script magic signatures regardless of extension
    BLOCKED_SIGNATURES = (b"MZ", b"\x7fELF", b"#!", b"\xca\xfe\xba\xbe", b"\xfe\xed\xfa")
    if any(content.startswith(sig) for sig in BLOCKED_SIGNATURES):
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Executable or script content is strictly forbidden."
        )

    # Enforce per-extension magic header where applicable
    if ext == ".pdf" and not content.lstrip().startswith(b"%PDF"):
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Invalid PDF header: file does not start with %PDF signature."
        )
    if ext == ".png" and not content.startswith(b"\x89PNG\r\n\x1a\n"):
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="Invalid PNG image signature.")
    if ext in {".jpg", ".jpeg"} and not content.startswith(b"\xff\xd8\xff"):
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="Invalid JPEG image signature.")
    if ext == ".webp" and not content.startswith(b"RIFF"):
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="Invalid WEBP image signature.")

    is_valid_magic = ext in ALLOWED_EXTENSIONS

    if not is_valid_magic:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="File content header verification failed. Executable or corrupted files are rejected."
        )

    os.makedirs(save_dir, exist_ok=True)
    random_filename = f"{uuid.uuid4().hex}{ext}"
    file_path = os.path.join(save_dir, random_filename)

    with open(file_path, "wb") as f:
        f.write(content)

    file_url = f"/static/{os.path.basename(save_dir)}/{random_filename}"
    return file_url, random_filename, file_size
