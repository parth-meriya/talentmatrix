import pytest
from app.auth.security import hash_password
from app.models.user import User
from app.models.institute import Institute, InstituteAdmin

def test_unauthorized_assessment_creation(test_client, db_session):
    """
    Asserts that standard students are blocked from creating assessments.
    """
    # Setup student credentials
    student_user = User(
        email="student_test@technology.edu",
        password_hash=hash_password("password123"),
        role="student"
    )
    db_session.add(student_user)
    db_session.commit()

    # Authenticate student
    login_payload = {
        "email": "student_test@technology.edu",
        "password": "password123"
    }
    login_res = test_client.post("/api/v1/auth/login", json=login_payload)
    assert login_res.status_code == 200
    token = login_res.json()["access_token"]
    
    # Attempt unauthorized action
    headers = {"Authorization": f"Bearer {token}"}
    create_payload = {
        "title": "Quantum Algorithms Test",
        "description": "Unauthorized creation attempt",
        "time_limit": 30,
        "questions": []
    }
    
    response = test_client.post("/api/v1/assessments/create", json=create_payload, headers=headers)
    assert response.status_code == 403
