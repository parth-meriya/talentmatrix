import pytest
from app.models.user import User
from app.auth.security import hash_password

def _seed_user(db_session):
    user = User(
        email="profile_test_user@technology.edu",
        password_hash=hash_password("password123"),
        role="student"
    )
    db_session.add(user)
    db_session.commit()
    db_session.refresh(user)
    return user

def test_unauthorized_profile_access(test_client):
    res = test_client.get("/api/v1/profile")
    assert res.status_code == 403 or res.status_code == 401

def test_profile_login_and_fetch(test_client, db_session):
    _seed_user(db_session)
    login_res = test_client.post("/api/v1/auth/login", json={
        "email": "profile_test_user@technology.edu",
        "password": "password123"
    })
    assert login_res.status_code == 200
    token = login_res.json()["access_token"]
    headers = {"Authorization": f"Bearer {token}"}

    # Fetch profile
    prof_res = test_client.get("/api/v1/profile", headers=headers)
    assert prof_res.status_code == 200
    data = prof_res.json()
    assert data["email"] == "profile_test_user@technology.edu"
    assert data["role"] == "student"

    # Fetch security
    sec_res = test_client.get("/api/v1/profile/security", headers=headers)
    assert sec_res.status_code == 200

    # Fetch activity
    act_res = test_client.get("/api/v1/profile/activity", headers=headers)
    assert act_res.status_code == 200
