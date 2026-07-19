import pytest
from app.auth.security import hash_password
from app.models.user import User

def test_health_check(test_client):
    """
    Asserts server responds with healthy check states.
    """
    response = test_client.get("/")
    assert response.status_code == 200
    assert "healthy" in response.json()["status"]

def test_login_flow(test_client, db_session):
    """
    Verifies authentication token exchanges.
    """
    # Setup test credentials
    hashed = hash_password("pass123!")
    user = User(
        email="test_admin@talentmatrix.com", 
        password_hash=hashed, 
        role="super_admin"
    )
    db_session.add(user)
    db_session.commit()
    
    # Authenticate credentials payload
    payload = {
        "email": "test_admin@talentmatrix.com",
        "password": "pass123!"
    }
    response = test_client.post("/api/v1/auth/login", json=payload)
    assert response.status_code == 200
    
    data = response.json()
    assert "access_token" in data
    assert "refresh_token" in data
    assert data["role"] == "super_admin"
