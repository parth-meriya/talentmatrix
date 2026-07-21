"""
Integration tests using conftest.py fixtures for isolated in-memory SQLite database.
Seeds its own test data into the fixture-provided db_session.
"""
import pytest
import sys
import os

sys.path.append(os.path.abspath(os.path.join(os.path.dirname(__file__), "..")))

from app.auth.security import hash_password
from app.models.user import User
from app.models.institute import Institute, InstituteAdmin
from app.models.student import Student, Department


def _seed(db_session):
    """Seed minimal test data into the fixture's in-memory session."""
    # Super Admin
    super_user = User(email="admin@talentmatrix.com", password_hash=hash_password("admin123"), role="super_admin")
    db_session.add(super_user)

    # Institute Admin
    inst_user = User(email="inst_admin@technology.edu", password_hash=hash_password("admin123"), role="institute_admin")
    db_session.add(inst_user)

    # Student User
    student_user = User(email="student1@technology.edu", password_hash=hash_password("password123"), role="student")
    db_session.add(student_user)
    db_session.flush()

    # Institute
    inst = Institute(name="Test Institute", domain="technology.edu", address="Test Address")
    db_session.add(inst)
    db_session.flush()

    # Institute Admin Profile
    admin_profile = InstituteAdmin(user_id=inst_user.id, institute_id=inst.id, full_name="Test Admin")
    db_session.add(admin_profile)

    # Department
    dept = Department(institute_id=inst.id, name="Computer Science")
    db_session.add(dept)
    db_session.flush()

    # Student Profile
    student = Student(
        user_id=student_user.id,
        institute_id=inst.id,
        department_id=dept.id,
        enrollment_number="EN101",
        full_name="Test Student",
        current_cgpa=8.5
    )
    db_session.add(student)
    db_session.flush()


def test_health_check(test_client):
    response = test_client.get("/")
    assert response.status_code == 200
    assert response.json()["status"] == "healthy"


def test_student_login_and_profile(test_client, db_session):
    _seed(db_session)

    # Login
    payload = {"enrollment_number": "EN101", "password": "password123"}
    login_res = test_client.post("/api/v1/auth/login", json=payload)
    assert login_res.status_code == 200

    token_data = login_res.json()
    assert "access_token" in token_data
    assert token_data["role"] == "student"

    headers = {"Authorization": f"Bearer {token_data['access_token']}"}

    # Profile
    profile_res = test_client.get("/api/v1/students/profile", headers=headers)
    assert profile_res.status_code == 200
    assert profile_res.json()["enrollment_number"] == "EN101"
    assert profile_res.json()["full_name"] == "Test Student"

    # Career Recommendations
    rec_res = test_client.get("/api/v1/students/recommendations", headers=headers)
    assert rec_res.status_code == 200
    assert "student_name" in rec_res.json()


def test_faculty_login_and_reports(test_client, db_session):
    _seed(db_session)

    # Login
    payload = {"email": "inst_admin@technology.edu", "password": "admin123"}
    login_res = test_client.post("/api/v1/auth/login", json=payload)
    assert login_res.status_code == 200

    token_data = login_res.json()
    assert token_data["role"] == "institute_admin"

    headers = {"Authorization": f"Bearer {token_data['access_token']}"}

    # Student roster
    students_res = test_client.get("/api/v1/institutes/students", headers=headers)
    assert students_res.status_code == 200
    assert len(students_res.json()) > 0

    # CSV report download
    report_res = test_client.get("/api/v1/institutes/reports/download?format=csv", headers=headers)
    assert report_res.status_code == 200
    assert report_res.headers["content-type"].startswith("text/csv")
