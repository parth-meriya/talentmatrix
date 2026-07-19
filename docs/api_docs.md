# TalentMatrix API Reference Manual

This guide describes the HTTP REST API controllers exposed by the TalentMatrix backend under `/api/v1`.

---

## 🔑 Authentication Endpoints

### 1. `POST /auth/login`
Authenticates credentials and returns access & refresh tokens.
* **Payload**:
  ```json
  {
    "email": "inst_admin@technology.edu",
    "password": "admin123"
  }
  ```
  *(or specify `enrollment_number` instead of `email` for students)*
* **Response (200 OK)**:
  ```json
  {
    "access_token": "eyJhbGciOiJIUzI...",
    "refresh_token": "eyJhbGciOiJIUzI...",
    "token_type": "bearer",
    "role": "institute_admin",
    "user_id": 2,
    "email": "inst_admin@technology.edu"
  }
  ```

### 2. `POST /auth/refresh`
Refreshes an expired access token.
* **Payload**:
  ```json
  {
    "refresh_token": "eyJhbGciOiJIUzI..."
  }
  ```

---

## 👤 Student Endpoints

### 1. `GET /students/profile`
Returns the logged-in student's academic profile, projects, and skills.
* **Authorization**: Bearer token (Student role)

### 2. `GET /students/recommendations`
Renders AI skill recommendations and optimal job placements.

---

## 🏫 Institute Endpoints

### 1. `POST /institutes/students/import`
Accepts a multi-part form CSV file upload containing student roster details.
* **Headers**: `Content-Type: multipart/form-data`
* **CSV Columns**: `email`, `password`, `enrollment_number`, `full_name`, `cgpa`

### 2. `GET /institutes/reports/download`
Downloads student roster lists in CSV or Excel format.
* **Query Parameters**: `format` (e.g. `csv`, `excel`)
