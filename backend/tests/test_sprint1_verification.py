import pytest
from app.models.user import User
from app.models.institute import Institute, InstituteAdmin
from app.models.student import Student
from app.auth.security import hash_password


def test_resume_upload_and_verification_recalculation(test_client, db_session):
    # 1. Seed Data
    inst = Institute(name="Sprint 1 Tech", domain="s1.edu")
    db_session.add(inst)
    db_session.flush()

    ia_user = User(email="ia_s1@s1.edu", password_hash=hash_password("admin123"), role="institute_admin")
    db_session.add(ia_user)
    db_session.flush()

    ia_profile = InstituteAdmin(user_id=ia_user.id, institute_id=inst.id, full_name="Sprint Admin")
    db_session.add(ia_profile)

    st_user = User(email="st_s1@s1.edu", password_hash=hash_password("password123"), role="student")
    db_session.add(st_user)
    db_session.flush()

    st_profile = Student(
        user_id=st_user.id,
        institute_id=inst.id,
        enrollment_number="S1-101",
        full_name="Sprint Candidate",
        current_cgpa=9.1,
        profile_status="approved",
        is_active=True
    )
    db_session.add(st_profile)
    db_session.commit()

    # 2. Login as Student
    st_token = test_client.post("/api/v1/auth/login", json={"enrollment_number": "S1-101", "password": "password123"}).json()["access_token"]
    st_headers = {"Authorization": f"Bearer {st_token}"}

    # 3. Upload Resume v1 (.docx text mock)
    files = {"file": ("resume_v1.docx", b"Software Engineer Resume Python FastAPI React", "application/vnd.openxmlformats-officedocument.wordprocessingml.document")}
    upload_res = test_client.post("/api/v1/resume/upload", files=files, headers=st_headers)
    assert upload_res.status_code == 200
    resume_id = upload_res.json()["id"]
    assert upload_res.json()["version_number"] == 1

    # 4. Login as Institute Admin & Submit Review
    ia_token = test_client.post("/api/v1/auth/login", json={"email": "ia_s1@s1.edu", "password": "admin123"}).json()["access_token"]
    ia_headers = {"Authorization": f"Bearer {ia_token}"}

    review_payload = {
        "resume_id": resume_id,
        "status": "approved",
        "review_rating": 4.5,
        "feedback_comments": "Excellent ATS structure and project alignment.",
        "checklist": {"formatting": True, "projects": True, "skills": True, "experience": True}
    }
    review_res = test_client.post("/api/v1/resume/review", json=review_payload, headers=ia_headers)
    assert review_res.status_code == 200
    assert review_res.json()["status"] == "approved"
    assert review_res.json()["is_active"] is True

    # 5. Check Candidate Verification Details for Student
    ver_res = test_client.get("/api/v1/verification", headers=st_headers)
    assert ver_res.status_code == 200
    assert ver_res.json()["overall_score"] > 50.0
    assert "badge" in ver_res.json()

    # 6. Check Verification History Timeline
    hist_res = test_client.get("/api/v1/verification/history", headers=st_headers)
    assert hist_res.status_code == 200
    assert len(hist_res.json()) > 0
