import pytest
from app.models.user import User
from app.models.institute import Institute, InstituteAdmin
from app.models.student import Student, Department
from app.auth.security import hash_password


def _seed_workflow_data(db_session):
    # Super Admin
    sa = User(email="super_workflow@admin.com", password_hash=hash_password("admin123"), role="super_admin")
    db_session.add(sa)

    # Institute & Admin
    inst = Institute(name="Workflow Tech", domain="wf.edu")
    db_session.add(inst)
    db_session.flush()

    ia_user = User(email="ia_workflow@wf.edu", password_hash=hash_password("admin123"), role="institute_admin")
    db_session.add(ia_user)
    db_session.flush()

    ia_profile = InstituteAdmin(user_id=ia_user.id, institute_id=inst.id, full_name="Admin Director")
    db_session.add(ia_profile)

    # Student User & Profile
    st_user = User(email="st_workflow@wf.edu", password_hash=hash_password("password123"), role="student")
    db_session.add(st_user)
    db_session.flush()

    st_profile = Student(
        user_id=st_user.id,
        institute_id=inst.id,
        enrollment_number="WF101",
        full_name="Workflow Student",
        current_cgpa=8.8,
        profile_status="pending"
    )
    db_session.add(st_profile)
    db_session.commit()
    return inst, ia_user, st_user, st_profile


def test_student_profile_approval_workflow(test_client, db_session):
    inst, ia_user, st_user, st_profile = _seed_workflow_data(db_session)

    # 1. Login as Institute Admin
    login_res = test_client.post("/api/v1/auth/login", json={"email": "ia_workflow@wf.edu", "password": "admin123"})
    assert login_res.status_code == 200
    ia_token = login_res.json()["access_token"]
    ia_headers = {"Authorization": f"Bearer {ia_token}"}

    # 2. Get Pending Student Profiles
    pending_res = test_client.get("/api/v1/workflows/students/pending", headers=ia_headers)
    assert pending_res.status_code == 200
    assert len(pending_res.json()) > 0

    # 3. Approve Student Profile
    approve_res = test_client.post(f"/api/v1/workflows/students/{st_profile.id}/approve", headers=ia_headers)
    assert approve_res.status_code == 200
    assert approve_res.json()["profile_status"] == "approved"
    assert "verification_score" in approve_res.json()


def test_placement_drive_workflow(test_client, db_session):
    inst, ia_user, st_user, st_profile = _seed_workflow_data(db_session)

    # Login as Institute Admin & approve student profile first
    ia_token = test_client.post("/api/v1/auth/login", json={"email": "ia_workflow@wf.edu", "password": "admin123"}).json()["access_token"]
    ia_headers = {"Authorization": f"Bearer {ia_token}"}
    test_client.post(f"/api/v1/workflows/students/{st_profile.id}/approve", headers=ia_headers)

    # 1. Create Placement Drive
    drive_payload = {
        "company_name": "Google",
        "title": "Software Engineering 2026 Drive",
        "role_title": "Software Engineer",
        "package_lpa": 24.0,
        "min_cgpa": 7.5,
        "min_verification_score": 50.0
    }
    drive_res = test_client.post("/api/v1/workflows/placement-drives/create", json=drive_payload, headers=ia_headers)
    assert drive_res.status_code == 200
    drive_id = drive_res.json()["drive_id"]

    # 2. Login as Student
    st_token = test_client.post("/api/v1/auth/login", json={"enrollment_number": "WF101", "password": "password123"}).json()["access_token"]
    st_headers = {"Authorization": f"Bearer {st_token}"}

    # 3. Fetch Drives
    drives_list_res = test_client.get("/api/v1/workflows/placement-drives", headers=st_headers)
    assert drives_list_res.status_code == 200
    assert drives_list_res.json()[0]["is_eligible"] is True

    # 4. Apply to Drive
    apply_res = test_client.post(f"/api/v1/workflows/placement-drives/{drive_id}/apply", headers=st_headers)
    assert apply_res.status_code == 200
    assert apply_res.json()["status"] == "applied"
