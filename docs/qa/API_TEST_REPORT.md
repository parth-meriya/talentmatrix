# TalentMatrix AI — FastAPI Endpoint & API Test Report (Phase 13)

**Test Environments:**
- **Isolated Local FastAPI (`http://127.0.0.1:8000/api/v1`)** — backed by isolated SQLite QA database + `MockAIProvider` (91 unique HTTP test checks + WebSocket check)
- **Live Render Production (`https://talentmatrix-qm1r.onrender.com/api/v1`)** — read-only health, login, profile, and domain GET audit (16 endpoint checks)

---

## 1. HTTP Status Code Verification Summary

| HTTP Code | Expected Semantic | Observed Behavior |
|---|---|---|
| `200` | Successful GET/POST/PUT/PATCH/DELETE | Observed on healthy auth, profiles, student/institute/recruiter/admin routes |
| `400` | Invalid credentials, duplicate register, duplicate submit, bad upload | Observed on invalid login, empty login, duplicate student reg, `.exe` upload, duplicate exam/job/drive apply |
| `401` | Unauthenticated protected endpoint | Observed on `GET /students/profile` without token (`401`), **missing** on `/workflows/download-file` and `/workflows/students/{id}/verification-score` (`200`) |
| `403` | RBAC forbidden / account lockout | Observed on cross-role `/admin/institutes`, 6th failed login lockout, self-review resume, Co B stage change; **missing** on cross-institute workflows/assessments & cross-company feedback/offers |
| `404` | Resource not found / hidden cross-tenant job | Observed on Co B accessing Co A `JobPost` (`/companies/jobs/{id}/*`) |
| `422` | Pydantic schema validation error | Observed on missing required fields (`job_post_id`, `offer_letter_url`, `path`, `query`) |
| `429` | Rate limiting exceeded | **NOT OBSERVED (0/15)** — missing rate limiter |
| `500` | Unexpected server error | **Observed on 4 local endpoints** (`/auth/me/data-export`, `/assessments/practice/generate`, `/resume/analyze`, `/companies/candidates/compare`) **and 2 live Render endpoints** (`/analytics/institute`, `/workflows/placement-drives`) |

---

## 2. Key Executed API Findings by Router

### Authentication & Privacy (`app/api/auth.py`)
- **PASS:** `POST /auth/login` (`200` for all 4 roles via email or `enrollment_number`), `POST /auth/refresh` (`200`), `GET /auth/sessions` (`200`), `POST /auth/register/student` (`200` + duplicate `400`), `POST /auth/register/recruiter` (`200`), lockout after 5 bad passwords (`403`).
- **FAIL:**
  - `POST /auth/register/student` accepts `"123"` weak password (`200`).
  - `POST /auth/refresh` accepts old refresh token when reused within same second (`200`).
  - `GET /auth/me/data-export` crashes with `500` (`ImportError: StudentAssessmentScore`).
  - `POST /auth/login` lacks `429` rate limiting.

### Resumes & Workflows (`app/api/resume.py`, `app/api/workflows.py`)
- **PASS:** `POST /resume/upload` PDF (`200`) & DOCX (`200`), `.exe` reject (`400`), 0-byte PDF reject (`400`), `>10MB` reject (`400`), student self-review blocked (`403`), institute approve (`200`), `GET /verification` (`200`), placement drive create/apply/duplicate block (`200`/`400`), drive delete by Inst B blocked (`403`).
- **FAIL:**
  - `GET /workflows/download-file` allows unauthenticated LFI (`?path=app/core/config.py`, `?path=../.env` → `200`) and unauthenticated resume download (`200`).
  - `GET /workflows/students/{id}/verification-score` returns `200` without authentication.
  - `POST /resume/upload` accepts spoofed `MZ` executable bytes inside `.pdf` (`200`).
  - `POST /resume/analyze` crashes with `500` (missing `await` on `upload_resume`).
  - `POST /workflows/students/{id}/approve` and `POST /workflows/resumes/{id}/review` allow cross-institute actions (`200` instead of `403`).

### Assessments (`app/api/assessment.py`)
- **PASS:** `POST /assessments/create` (`200`), `POST /assessments/generate-from-resume` with `50` questions (`200`), `POST /assessments/submit/{id}` grades server-side and ignores client `marks_obtained: 9999` (`200`, `marks_obtained=10.0`), duplicate submit blocked (`400`).
- **FAIL:**
  - `GET /assessments/detail/{id}` leaks `"is_correct": true/false` to students (`200`).
  - `POST /assessments/practice/generate` crashes with `500` (`ProgrammingError` binding `dict` into `Option.option_text`).
  - `GET /assessments/detail/{id}` and `DELETE /assessments/{id}` allow cross-institute read/delete (`200`).

### Institute, Analytics & Reports (`app/api/institute.py`, `app/api/analytics.py`)
- **PASS:** `POST /institutes/students/create`, `GET /institutes/students`, `PUT /institutes/students/{id}` (`200` for own institute, `403` for Inst B), `GET /institutes/reports/download?format=csv` and `xlsx` (`200`), `GET /analytics/institute`, `/analytics/platform`, `/analytics/institute/skills`, `/analytics/admin/learning` (`200` locally after `8de896e`).
- **FAIL:** Live Render deployment currently returns `500` on `GET /analytics/institute` and `GET /workflows/placement-drives` until `8de896e` is deployed.

### Recruiter, Enterprise Suite & Digital Offers (`app/api/company.py`, `enterprise_recruiter.py`, `digital_offer.py`)
- **PASS:** `POST /companies/jobs` (`200`), `GET /companies/jobs`, `/dashboard`, `/ai-dashboard`, `/documents`, `/talent-pools`, `/calendar/events`, `/calendar/export.ics`, `/analytics` (`200`), `POST /companies/public/jobs/{id}/apply` (`200` + dup `400`), `POST /companies/jobs/{id}/ai-rank` (`200`), `GET/PUT/DELETE /companies/jobs/{id}` & `PATCH /companies/applications/{id}/stage` enforce company isolation (`404`/`403`), `PUT /offers/{id}/respond` (`200`).
- **FAIL:**
  - `POST /companies/candidates/compare` crashes with `500` (`AttributeError` on `Resume.ats_score` / `Student.cgpa`).
  - `POST /companies/interviews/feedback` and `POST /offers/issue` lack company ownership checks (`200` for Company B on Company A's application).

### AI Coach, Learning, Gamification, Chat & Search
- **PASS:** `GET /coach/dashboard`, `POST /coach/chat` (long query & prompt injection), `GET /learning/roadmaps`, `GET /learning/roadmaps/{id}`, `POST /learning/lessons/{id}/complete`, `GET /gamification/profile`, `GET /gamification/leaderboard`, `GET /notifications`, `GET /chat/conversations`, `GET /search/global` (`200`, safe against `' OR 1=1--`).
- **FAIL:** `POST /coach/chat` accepts empty string `""` (`200`), `WS /chat/ws/{user_id}` accepts unauthenticated connections.
