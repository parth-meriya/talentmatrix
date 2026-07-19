import unittest
import sys
import os

# Adjust paths to import app modules
sys.path.append(os.path.abspath("d:/Project/Model/AI Model/backend"))

from fastapi.testclient import TestClient
from app.main import app

client = TestClient(app)

class TestIntegration(unittest.TestCase):
    def test_health_check(self):
        response = client.get("/")
        self.assertEqual(response.status_code, 200)
        self.assertIn("healthy", response.json()["status"])

    def test_student_login_and_auth_flow(self):
        # 1. Login with student enrollment credentials
        payload = {
            "enrollment_number": "EN101",
            "password": "password123"
        }
        login_res = client.post("/api/v1/auth/login", json=payload)
        self.assertEqual(login_res.status_code, 200)
        
        token_data = login_res.json()
        self.assertIn("access_token", token_data)
        self.assertEqual(token_data["role"], "student")
        
        access_token = token_data["access_token"]
        headers = {"Authorization": f"Bearer {access_token}"}
        
        # 2. Query Student profile
        profile_res = client.get("/api/v1/students/profile", headers=headers)
        self.assertEqual(profile_res.status_code, 200)
        
        profile = profile_res.json()
        self.assertEqual(profile["enrollment_number"], "EN101")
        self.assertEqual(profile["full_name"], "Albert Einstein")

        # 3. Retrieve Career Recommendations
        rec_res = client.get("/api/v1/students/recommendations", headers=headers)
        self.assertEqual(rec_res.status_code, 200)
        self.assertIn("student_name", rec_res.json())

    def test_faculty_login_and_reports_flow(self):
        # 1. Login with faculty admin credentials
        payload = {
            "email": "inst_admin@technology.edu",
            "password": "admin123"
        }
        login_res = client.post("/api/v1/auth/login", json=payload)
        self.assertEqual(login_res.status_code, 200)
        
        token_data = login_res.json()
        self.assertEqual(token_data["role"], "institute_admin")
        
        access_token = token_data["access_token"]
        headers = {"Authorization": f"Bearer {access_token}"}
        
        # 2. Get students roster list
        students_res = client.get("/api/v1/institutes/students", headers=headers)
        self.assertEqual(students_res.status_code, 200)
        self.assertTrue(len(students_res.json()) > 0)
        
        # 3. Download placement metrics reports
        report_res = client.get("/api/v1/institutes/reports/download?format=csv", headers=headers)
        self.assertEqual(report_res.status_code, 200)
        self.assertTrue(report_res.headers["content-type"].startswith("text/csv"))

if __name__ == '__main__':
    unittest.main()
