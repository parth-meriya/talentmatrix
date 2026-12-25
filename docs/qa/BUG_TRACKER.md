# TalentMatrix AI — Master QA Bug Tracker

**Audit Date:** 2026-12-13  
**Bug Status Policy:** Audit-only phase (no application bug fixes applied during QA; `8de896e` was committed locally prior to audit start and remains unpushed due to network SSL block).

| Severity | Count | Bug IDs |
|---|---:|---|
| **P0 — Critical** | 9 | `BUG-001` – `BUG-009` |
| **P1 — High** | 14 | `BUG-010` – `BUG-023` |
| **P2 — Medium** | 12 | `BUG-024` – `BUG-035` |
| **P3 — Low** | 3 | `BUG-036` – `BUG-038` |
| **Total** | **38** | — |

---

## P0 — Critical Bugs (9)

### BUG-001: Unauthenticated Arbitrary File Read / Path Traversal (LFI) in `/workflows/download-file`
- **Severity:** P0 — Critical
- **Affected module / role:** Workflows / Unauthenticated (Any internet user)
- **Page URL / Endpoint:** `GET /api/v1/workflows/download-file?path=...`
- **Environment:** Local Isolated & Live Render Deployment
- **Preconditions:** Backend running.
- **Steps to reproduce:**
  1. Send unauthenticated `GET /api/v1/workflows/download-file?path=app/core/config.py`.
  2. Send unauthenticated `GET /api/v1/workflows/download-file?path=../.env`.
- **Expected result:** `HTTP 401/403` when unauthenticated, and `HTTP 400/404` rejecting any path outside `static/`.
- **Actual result:** Both returned `HTTP 200` with full contents (`1542` bytes for `config.py`; `384` bytes for `.env` containing DB credentials and API secrets).
- **Supporting evidence:** `qa_backend_part2.json` (`QA-SEC-LFI-CONFIG`, `QA-SEC-LFI-ENV`).
- **Browser console error / API error:** N/A (returns `200 OK`).
- **Suspected root cause:** `download_file_endpoint` in `backend/app/api/workflows.py` (lines 277–352) has no `get_current_user` dependency and resolves `os.path.abspath(clean_path)` without canonical path-prefix validation against `static/`.
- **Recommended fix:** Require JWT authentication + ownership/tenant checks, canonicalize `os.path.realpath`, reject `..` traversal, and enforce strict containment inside the allowed static directory.
- **Current status:** Open

### BUG-002: Unauthenticated Access to Student Resume PDFs via `/workflows/download-file`
- **Severity:** P0 — Critical
- **Affected module / role:** Resumes / Student PII (Unauthenticated)
- **Page URL / Endpoint:** `GET /api/v1/workflows/download-file?path=/static/resumes/<file>`
- **Environment:** Local Isolated & Live Render Deployment
- **Preconditions:** Any uploaded resume path is known or guessed.
- **Steps to reproduce:** Call `GET /api/v1/workflows/download-file?path=/static/resumes/...` without an `Authorization` header.
- **Expected result:** `HTTP 401 Unauthorized`.
- **Actual result:** Returned `HTTP 200` (`199` bytes PDF attachment) without authentication; if file is absent on disk, synthesizes a fallback PDF containing student name, enrollment number, CGPA, and email.
- **Supporting evidence:** `qa_backend_part2.json` (`QA-SEC-UNAUTH-RESUME`).
- **Suspected root cause:** `download_file_endpoint` lacks auth and `app.mount("/static", ...)` also exposes `static/resumes/` publicly.
- **Recommended fix:** Remove public `/static/resumes` exposure or require short-lived signed URLs/authenticated download endpoint verifying student/institute/recruiter authorization.
- **Current status:** Open

### BUG-003: Assessment Answer Key (`Option.is_correct`) Leaked to Students Before Submission
- **Severity:** P0 — Critical
- **Affected module / role:** Assessments / Student
- **Page URL / Endpoint:** `GET /api/v1/assessments/detail/{id}`
- **Environment:** Local Isolated & Live Render
- **Preconditions:** Published assessment exists for student's institute.
- **Steps to reproduce:** Log in as Student and call `GET /api/v1/assessments/detail/{id}`.
- **Expected result:** Questions and options returned without `is_correct` boolean flags.
- **Actual result:** JSON payload includes `"is_correct": true` and `"is_correct": false` on every `Option` object.
- **Supporting evidence:** `qa_backend_part2.json` (`QA-SEC-ANSWER-LEAK`); `backend/app/schemas/assessment.py` (`OptionOut` vs `AssessmentDetailOut`).
- **Suspected root cause:** `get_assessment_detail` returns `AssessmentDetailOut` using `OptionOut`, which includes `is_correct: bool` for all roles including `student`.
- **Recommended fix:** Use a separate student response schema (`StudentOptionOut` omitting `is_correct`) whenever `current_user.role == "student"`.
- **Current status:** Open

### BUG-004: Cross-Institute IDOR — Institute A Can Approve Institute B Students
- **Severity:** P0 — Critical
- **Affected module / role:** Workflows / Institute Admin
- **Page URL / Endpoint:** `POST /api/v1/workflows/students/{student_id}/approve` (and `/reject`)
- **Environment:** Local Isolated & Live Render
- **Preconditions:** Two institutes (A and B); Student belongs to Institute B.
- **Steps to reproduce:** Authenticate as Institute A Admin and `POST /api/v1/workflows/students/{student_b_id}/approve`.
- **Expected result:** `HTTP 403 Forbidden`.
- **Actual result:** `HTTP 200 OK` — Institute A approved Institute B's student.
- **Supporting evidence:** `qa_backend_results.json` (`QA-TENANT-INST-APP`); `test_qa_regression.py` (`XFAIL`).
- **Suspected root cause:** `approve_student_profile` and `reject_student_profile` in `backend/app/api/workflows.py` do not check `student.institute_id == admin_profile.institute_id`.
- **Recommended fix:** Enforce `student.institute_id == admin_profile.institute_id` whenever `current_user.role == "institute_admin"`.
- **Current status:** Open

### BUG-005: Cross-Institute IDOR — Institute B Can Review/Reject Institute A Resumes
- **Severity:** P0 — Critical
- **Affected module / role:** Workflows / Institute Admin
- **Page URL / Endpoint:** `POST /api/v1/workflows/resumes/{resume_id}/review`
- **Environment:** Local Isolated & Live Render
- **Preconditions:** Resume ID 1 belongs to Institute A student.
- **Steps to reproduce:** Authenticate as Institute B Admin and `POST /api/v1/workflows/resumes/1/review` with `{"status": "rejected"}`.
- **Expected result:** `HTTP 403 Forbidden`.
- **Actual result:** `HTTP 200 OK` (`"Resume rejected successfully."`, lowering Institute A student's verification score).
- **Supporting evidence:** `qa_backend_part3.json` (`QA-TENANT-RES-REVIEW`).
- **Suspected root cause:** `review_resume` in `backend/app/api/workflows.py` fetches `Resume` by `id` without validating `student.institute_id` against the caller's `InstituteAdmin.institute_id`.
- **Recommended fix:** Verify `student.institute_id == admin_profile.institute_id` (unless `super_admin`) before mutating `Resume` or recalculating score.
- **Current status:** Open

### BUG-006: Cross-Institute IDOR — Institute B Can Delete Institute A Assessments
- **Severity:** P0 — Critical
- **Affected module / role:** Assessments / Institute Admin
- **Page URL / Endpoint:** `DELETE /api/v1/assessments/{id}`
- **Environment:** Local Isolated & Live Render
- **Preconditions:** Assessment created by Institute A.
- **Steps to reproduce:** Authenticate as Institute B Admin and send `DELETE /api/v1/assessments/{assess_a_id}`.
- **Expected result:** `HTTP 403 Forbidden`.
- **Actual result:** `HTTP 200 OK` — deleted Institute A's assessment.
- **Supporting evidence:** `qa_backend_results.json` (`QA-TENANT-ASSESS-DEL`).
- **Suspected root cause:** `delete_assessment` in `backend/app/api/assessment.py` queries `Assessment` by `id` without verifying `assessment.institute_id == admin.institute_id`.
- **Recommended fix:** Add institute tenant scope verification before delete.
- **Current status:** Open

### BUG-007: Cross-Company IDOR — Company B Can Submit Feedback & Advance Company A Application Stage
- **Severity:** P0 — Critical
- **Affected module / role:** Enterprise Recruiter / Recruiter
- **Page URL / Endpoint:** `POST /api/v1/companies/interviews/feedback`
- **Environment:** Local Isolated & Live Render
- **Preconditions:** `application_id=1` belongs to a `JobPost` owned by Company A.
- **Steps to reproduce:** Authenticate as Company B Recruiter and `POST /api/v1/companies/interviews/feedback` with `application_id: 1`.
- **Expected result:** `HTTP 403/404`.
- **Actual result:** `HTTP 200 OK` — created `InterviewFeedback` and modified Company A's `JobApplication`.
- **Supporting evidence:** `qa_backend_part3.json` (`QA-TENANT-REC-FEEDBACK`).
- **Suspected root cause:** `submit_interview_feedback` in `backend/app/api/enterprise_recruiter.py` does not verify `job_post.company_id == company.id`.
- **Recommended fix:** Check `JobApplication -> JobPost.company_id == caller_company.id` for `recruiter` role.
- **Current status:** Open

### BUG-008: Cross-Company IDOR — Company B Can Issue/Overwrite Digital Offer on Company A Application
- **Severity:** P0 — Critical
- **Affected module / role:** Digital Offers / Recruiter
- **Page URL / Endpoint:** `POST /api/v1/offers/issue`
- **Environment:** Local Isolated & Live Render
- **Preconditions:** `application_id=1` belongs to Company A.
- **Steps to reproduce:** Authenticate as Company B Recruiter and `POST /api/v1/offers/issue` with `application_id: 1` and `salary_offered: 1.0`.
- **Expected result:** `HTTP 403/404`.
- **Actual result:** `HTTP 200 OK` — Company B overwrote Company A's offer record (`salary_offered=1.0`, `offer_letter_url=/static/offers/x.pdf`).
- **Supporting evidence:** Command output in QA session (`Co B /offers/issue on Co A app_id=1: 200`).
- **Suspected root cause:** `issue_digital_offer` in `backend/app/api/digital_offer.py` does not check `job.company_id == recruiter_company.id`.
- **Recommended fix:** Enforce `job.company_id == company_user.company_id` before creating/updating `DigitalOffer`.
- **Current status:** Open

### BUG-009: Live Render Deployment Returns HTTP 500 on `/analytics/institute` and `/workflows/placement-drives`
- **Severity:** P0 — Critical
- **Affected module / role:** Deployment / Institute Admin, Student
- **Page URL / Endpoint:** `GET /api/v1/analytics/institute`, `GET /api/v1/workflows/placement-drives`
- **Environment:** Live Render (`https://talentmatrix-qm1r.onrender.com`)
- **Preconditions:** Fresh database initialized by currently deployed commit (`ac6fb74` or earlier).
- **Steps to reproduce:** Authenticate as `institute_admin` on Render and call `GET /api/v1/analytics/institute` or `GET /api/v1/workflows/placement-drives`.
- **Expected result:** `HTTP 200 OK` with analytics JSON and drives list.
- **Actual result:** Both return `HTTP 500 Internal Server Error` (`no such table: career_insights` / `no such table: placement_drives`).
- **Supporting evidence:** Render probe output + local fresh-DB reproduction (`task-8539.log`).
- **Suspected root cause:** `backend/app/models/__init__.py` on the deployed branch omitted `workflow` and `learning` models (local fix commit `8de896e` is pending push/deploy).
- **Recommended fix:** Push `8de896e` to `origin/main` and redeploy Render.
- **Current status:** Fixed locally (`8de896e`), Pending push & redeploy

---

## P1 — High Bugs (14)

### BUG-010: Runtime Crash on `/student/jobs` (`Cannot read properties of undefined (reading 'toUpperCase')`)
- **Severity:** P1 — High
- **Affected module / role:** Job Opportunities / Student
- **Page URL / Endpoint:** `/student/jobs` (`frontend/src/app/(dashboard)/student/jobs/page.tsx:122`)
- **Environment:** Local Browser (Playwright)
- **Preconditions:** Student has >= 1 job application.
- **Steps to reproduce:** Apply to a job as Student, then open `/student/jobs`.
- **Expected result:** Job board and "My Applications" list render cleanly with stage badge.
- **Actual result:** Entire page crashes with React runtime `TypeError: Cannot read properties of undefined (reading 'toUpperCase')`.
- **Supporting evidence:** Screenshot `docs/qa/evidence/student_jobs.png`; `qa_playwright_results.json` (`pageErrors`).
- **Suspected root cause:** Backend `GET /companies/public/my-applications` returns `current_stage`, whereas `student/jobs/page.tsx:122` reads `app.stage.toUpperCase()`.
- **Recommended fix:** Read `(app.stage || app.current_stage || "applied").toUpperCase()`.
- **Current status:** Open

### BUG-011: Recruiter Candidate Compare Feature Completely Broken (`403` in UI + `500` in API)
- **Severity:** P1 — High
- **Affected module / role:** Enterprise Candidate Compare / Recruiter
- **Page URL / Endpoint:** `/recruiter/candidates/compare` & `POST /api/v1/companies/candidates/compare`
- **Environment:** Local Browser & API
- **Preconditions:** Logged in as Recruiter.
- **Steps to reproduce:**
  1. Open `/recruiter/candidates/compare` in browser.
  2. Call `POST /api/v1/companies/candidates/compare` with `{"student_ids": [1, 2]}`.
- **Expected result:** Page lists eligible candidates and API returns side-by-side comparison JSON.
- **Actual result:** UI fires `GET /api/v1/admin/students/search` and gets `HTTP 403 Forbidden` (leaving candidate list empty); API `POST /companies/candidates/compare` throws `HTTP 500` (`AttributeError: 'Resume' object has no attribute 'ats_score'` and `'Student' object has no attribute 'cgpa'`).
- **Supporting evidence:** Screenshot `docs/qa/evidence/recruiter_compare.png`; `task-8677.log`.
- **Suspected root cause:** Page calls an admin-only search endpoint, and `CandidateComparisonEngine` references non-existent ORM columns `Resume.ats_score`, `Student.cgpa`, and `Student.verification_score`.
- **Recommended fix:** Provide a recruiter-scoped candidate search endpoint and update `candidate_comparison_engine.py` to read `Student.current_cgpa`, `VerificationScore.overall_score`, and `Resume.parsed_data`.
- **Current status:** Open

### BUG-012: `POST /api/v1/assessments/practice/generate` Crashes with HTTP 500
- **Severity:** P1 — High
- **Affected module / role:** Practice Assessments / Student
- **Page URL / Endpoint:** `POST /api/v1/assessments/practice/generate`
- **Environment:** Local Isolated API
- **Preconditions:** Logged in as Student.
- **Steps to reproduce:** Call `POST /api/v1/assessments/practice/generate` with `{"topic": "Python & SQL", "num_questions": 5, "difficulty": "medium"}`.
- **Expected result:** `HTTP 200 OK` with created practice assessment.
- **Actual result:** `HTTP 500 Internal Server Error` (`sqlite3.ProgrammingError: Error binding parameter 2: type 'dict' is not supported` inserting into `options.option_text`).
- **Supporting evidence:** `task-8677.log`; `qa_backend_results.json` (`QA-ASSESS-PRAC`).
- **Suspected root cause:** `generate_practice_assessment` in `backend/app/api/assessment.py` passes dict items rather than string text into `Option.option_text`.
- **Recommended fix:** Extract `opt["option_text"]` when constructing `Option` instances.
- **Current status:** Open

### BUG-013: `GET /api/v1/auth/me/data-export` Crashes with HTTP 500
- **Severity:** P1 — High
- **Affected module / role:** Privacy / GDPR Export / All Authenticated Users
- **Page URL / Endpoint:** `GET /api/v1/auth/me/data-export`
- **Environment:** Local Isolated API
- **Steps to reproduce:** Call `GET /api/v1/auth/me/data-export` with valid JWT.
- **Expected result:** `HTTP 200 OK` JSON export of user data.
- **Actual result:** `HTTP 500 Internal Server Error` (`ImportError: cannot import name 'StudentAssessmentScore' from 'app.models.assessment'`).
- **Supporting evidence:** `task-8677.log`; `qa_backend_results.json` (`QA-API-GDPR`).
- **Suspected root cause:** `export_user_data` in `backend/app/api/auth.py` imports non-existent `StudentAssessmentScore` and references `st.cgpa`, `st.is_verified`, `r.score`.
- **Recommended fix:** Use `Score`, `Student.current_cgpa`, `Student.profile_status`, and `Resume.review_rating` / `parsed_data`.
- **Current status:** Open

### BUG-014: `POST /api/v1/resume/analyze` Crashes with HTTP 500
- **Severity:** P1 — High
- **Affected module / role:** Resume Analysis / Student
- **Page URL / Endpoint:** `POST /api/v1/resume/analyze`
- **Environment:** Local Isolated API
- **Steps to reproduce:** Multipart upload valid PDF to `POST /api/v1/resume/analyze`.
- **Expected result:** `HTTP 200 OK`.
- **Actual result:** `HTTP 500 Internal Server Error` (`ResponseValidationError: input: <coroutine object upload_resume>`).
- **Supporting evidence:** `task-8677.log`; `qa_backend_results.json` (`QA-RES-ANALYZE-BUG`).
- **Suspected root cause:** Sync function `analyze_uploaded_file` in `backend/app/api/resume.py` (line 193) invokes `async def upload_resume(...)` without `await`.
- **Recommended fix:** Make `analyze_uploaded_file` `async def` and `await upload_resume(...)`.
- **Current status:** Open

### BUG-015: Cross-Institute IDOR — Institute B Can Read Institute A Assessment Details
- **Severity:** P1 — High
- **Affected module / role:** Assessments / Institute Admin
- **Page URL / Endpoint:** `GET /api/v1/assessments/detail/{id}`
- **Environment:** Local Isolated API
- **Steps to reproduce:** As Institute B Admin, request `GET /api/v1/assessments/detail/{assess_a_id}` created by Institute A.
- **Expected result:** `HTTP 403 Forbidden`.
- **Actual result:** `HTTP 200 OK` with full questions and answer key.
- **Supporting evidence:** `qa_backend_results.json` (`QA-TENANT-ASSESS-GET`).
- **Suspected root cause:** `get_assessment_detail` does not enforce `assessment.institute_id == caller_institute_id`.
- **Recommended fix:** Enforce institute ownership for both `student` and `institute_admin`.
- **Current status:** Open

### BUG-016: Unauthenticated WebSocket Chat Endpoint Allows User Impersonation
- **Severity:** P1 — High
- **Affected module / role:** Real-Time Chat / Unauthenticated
- **Page URL / Endpoint:** `WS /api/v1/chat/ws/{user_id}`
- **Environment:** Local Isolated API
- **Steps to reproduce:** Connect via WebSocket client to `ws://127.0.0.1:8000/api/v1/chat/ws/1` with no JWT/headers.
- **Expected result:** Connection rejected (`403` / close `1008`) without valid token matching `user_id`.
- **Actual result:** Handshake accepted immediately (`ws_manager.connect(websocket, user_id)`).
- **Supporting evidence:** WebSocket test output (`task-8677.log` shows `websocket_endpoint` reached `receive_json()`).
- **Suspected root cause:** `websocket_endpoint` in `backend/app/api/chat.py` performs no JWT authentication.
- **Recommended fix:** Require JWT token query/header validation before `websocket.accept()` and bind `user_id` to verified token identity.
- **Current status:** Open

### BUG-017: Student Verification Score Endpoint Publicly Accessible Without Authentication
- **Severity:** P1 — High
- **Affected module / role:** Verification / Unauthenticated
- **Page URL / Endpoint:** `GET /api/v1/workflows/students/{student_id}/verification-score`
- **Environment:** Local Isolated & Render
- **Steps to reproduce:** Send unauthenticated `GET /api/v1/workflows/students/1/verification-score`.
- **Expected result:** `HTTP 401 Unauthorized`.
- **Actual result:** `HTTP 200 OK` returning `overall_score`, `confidence_score`, `resume_quality_score`, etc.
- **Supporting evidence:** `qa_backend_results.json` (`QA-SEC-UNAUTH-VSCORE`).
- **Suspected root cause:** Route handler in `backend/app/api/workflows.py` omits `Depends(get_current_user)` and tenant checks.
- **Recommended fix:** Add `get_current_user` and verify caller is the student, their institute admin, an authorized recruiter, or `super_admin`.
- **Current status:** Open

### BUG-018: Missing Rate Limiting on Authentication & Upload Endpoints
- **Severity:** P1 — High
- **Affected module / role:** API Security / All
- **Page URL / Endpoint:** `POST /api/v1/auth/login` (and `/auth/register/*`, `/resume/upload`)
- **Environment:** Local Isolated & Render
- **Steps to reproduce:** Send 15 rapid failed `POST /api/v1/auth/login` requests across rotating emails.
- **Expected result:** IP/endpoint rate limiter returns `HTTP 429 Too Many Requests`.
- **Actual result:** All 15 requests processed (`HTTP 400`), zero `429` responses.
- **Supporting evidence:** `qa_backend_results.json` (`QA-SEC-RATELIMIT`).
- **Suspected root cause:** `RATE_LIMIT_PER_MINUTE = 60` exists in `config.py`, but no rate-limiting middleware (`slowapi` / Redis) is wired.
- **Recommended fix:** Add per-IP / per-user / per-endpoint rate limiting middleware with Redis backing.
- **Current status:** Open

### BUG-019: Weak Password Policy Bypassed on Registration
- **Severity:** P1 — High
- **Affected module / role:** Authentication / Student & Recruiter Registration
- **Page URL / Endpoint:** `POST /api/v1/auth/register/student` (and `recruiter`)
- **Environment:** Local Isolated API
- **Steps to reproduce:** Register a student with `"password": "123"`.
- **Expected result:** `HTTP 400/422` rejecting weak password.
- **Actual result:** `HTTP 200 OK` — account created and JWT issued for password `"123"`.
- **Supporting evidence:** `qa_backend_results.json` (`QA-AUTH-WEAKPW`).
- **Suspected root cause:** `validate_password_strength` exists in `backend/app/services/security_service.py` but is not invoked in `auth.py`, `admin.py`, or `institute.py`.
- **Recommended fix:** Enforce `validate_password_strength` in Pydantic schemas / registration & password-change endpoints.
- **Current status:** Open

### BUG-020: Spoofed Executable Upload Accepted as Valid `.pdf`
- **Severity:** P1 — High
- **Affected module / role:** File Upload Security / Student
- **Page URL / Endpoint:** `POST /api/v1/resume/upload`
- **Environment:** Local Isolated API
- **Steps to reproduce:** Upload `spoof.pdf` containing Windows PE executable bytes `MZ\x90\x00not a pdf` with `Content-Type: application/pdf`.
- **Expected result:** `HTTP 400` rejecting file whose magic bytes are not `%PDF`.
- **Actual result:** `HTTP 200 OK` — saved and displayed in Institute Resume Hub (`institute_resumes.png`, `spoof.pdf`).
- **Supporting evidence:** `qa_backend_results.json` (`QA-RES-SPOOF`) & screenshot `docs/qa/evidence/institute_resumes.png`.
- **Suspected root cause:** `validate_and_save_upload_file` in `backend/app/services/security_service.py` falls back permissively when magic bytes don't match.
- **Recommended fix:** Strictly verify `%PDF-` signature for `.pdf`, ZIP `PK\x03\x04` + `[Content_Types].xml` for `.docx`, and image signatures for PNG/JPG/WEBP; reject mismatches unconditionally.
- **Current status:** Open

### BUG-021: Missing Client-Side Role Guard in `DashboardLayout` Exposes Admin UI Shell to Unauthorized Roles
- **Severity:** P1 — High
- **Affected module / role:** Frontend Authorization / Student, Institute, Recruiter
- **Page URL / Endpoint:** `/admin`, `/institute`, `/recruiter` (`frontend/src/app/(dashboard)/layout.tsx`)
- **Environment:** Local Browser (Playwright)
- **Steps to reproduce:** Log in as Student (`EN101`), then navigate directly to `http://localhost:3000/admin`.
- **Expected result:** Immediate redirect to `/student` before rendering Admin components.
- **Actual result:** `Super Admin Control Center` UI renders on screen while API calls throw `403` console errors (`student_accessing_admin.png`).
- **Supporting evidence:** Screenshot `docs/qa/evidence/student_accessing_admin.png`; `qa_playwright_results.json`.
- **Suspected root cause:** `DashboardLayout` only checks `!user`, without enforcing route-prefix to `user.role` mapping.
- **Recommended fix:** Add immediate role-prefix route guard inside `DashboardLayout` redirecting mismatched roles before rendering children.
- **Current status:** Open

### BUG-022: Hardcoded Default `SECRET_KEY` Fallback in `config.py`
- **Severity:** P1 — High
- **Affected module / role:** Secrets Management / Platform-wide
- **Page URL / Endpoint:** `backend/app/core/config.py:18`
- **Environment:** Codebase / Deployment
- **Steps to reproduce:** Start backend without `SECRET_KEY` env var set.
- **Expected result:** Fail fast in production if `SECRET_KEY` is missing or weak.
- **Actual result:** Defaults to hardcoded string in source control (`config.py:18`), allowing JWT forgery if omitted in deployment.
- **Supporting evidence:** Static code inspection (`backend/app/core/config.py:18`).
- **Recommended fix:** Require explicit `SECRET_KEY` via environment variable in production (fail startup if unset/default).
- **Current status:** Open

### BUG-023: `GeminiProvider` Blocks `>30s` Without Per-Call Timeout Across 24 Fallback Attempts
- **Severity:** P1 — High
- **Affected module / role:** AI Integration / Performance & Reliability
- **Page URL / Endpoint:** `backend/app/services/ai_service.py` (`POST /resume/upload`, `/coach/chat`, `/assessments/*`)
- **Environment:** Local Isolated (with Gemini key configured & blocked/slow network)
- **Steps to reproduce:** Trigger `/resume/upload` when `GEMINI_API_KEY` is set but Gemini API is unreachable/slow.
- **Expected result:** Fast per-call timeout (`<= 8-10s`) and quick fallback without HTTP request timeout.
- **Actual result:** `POST /resume/upload` exceeded 30s (`httpx.ReadTimeout`) because `AIRouter` + `GeminiProvider` runs up to `4 models * 3 retries * 2 modes` synchronously without a client HTTP timeout.
- **Supporting evidence:** `task-8660` (`httpcore.ReadTimeout: timed out` at `qa_backend_audit.py` line 193).
- **Suspected root cause:** `GeminiProvider` constructs `genai.Client(api_key=api_key)` with no `http_options` timeout and loops over 4 models inside `AIRouter`'s 3-attempt loop.
- **Recommended fix:** Configure short per-request timeout on `genai.Client`, reduce model fallback fan-out, and fail fast into circuit breaker.
- **Current status:** Open

---

## P2 — Medium Bugs (12)

### BUG-024: Missing `Strict-Transport-Security` (HSTS) Header & Permissive CSP (`unsafe-inline` / `unsafe-eval`)
- **Severity:** P2 — Medium
- **Affected module / role:** Security Headers / Platform-wide
- **Page URL / Endpoint:** All endpoints (`backend/app/core/security_headers.py`)
- **Actual result:** `Strict-Transport-Security` header is absent on local and Render responses; CSP includes `http:`, `'unsafe-inline'`, and `'unsafe-eval'`.
- **Supporting evidence:** `qa_backend_results.json` (`QA-SEC-01`) and `task-8664` Render headers check.
- **Recommended fix:** Add HSTS (`max-age=31536000; includeSubDomains`) in production and tighten CSP directives.
- **Current status:** Open

### BUG-025: Wildcard CORS (`Access-Control-Allow-Origin: *`) Enabled in Production
- **Severity:** P2 — Medium
- **Affected module / role:** CORS Policy / Platform-wide
- **Page URL / Endpoint:** `backend/app/main.py:146-153`
- **Actual result:** `OPTIONS /auth/login` with arbitrary origin `https://evil-attacker.example.com` and live Render both return `Access-Control-Allow-Origin: *`.
- **Supporting evidence:** `qa_backend_results.json` (`QA-SEC-02`) and `task-8664` (`Render CORS: 200 *`).
- **Recommended fix:** Restrict `allow_origins` to trusted Vercel/local origins via environment configuration and explicitly list methods/headers.
- **Current status:** Open

### BUG-026: Rotated Refresh Token Remains Valid Within Same Second (`POST /auth/refresh`)
- **Severity:** P2 — Medium
- **Affected module / role:** Auth Session Security / All
- **Page URL / Endpoint:** `POST /api/v1/auth/refresh`
- **Actual result:** Reusing the previous refresh token immediately after rotation returned `HTTP 200` because JWT `exp`/`sub` generated within the same second matched `User.refresh_token` string identically.
- **Supporting evidence:** `qa_backend_results.json` (`QA-AUTH-REFRESH-REUSE`).
- **Recommended fix:** Include a unique `jti` (UUID) claim in every refresh token and store hashed tokens per session (`UserLoginSession.refresh_token_hash`).
- **Current status:** Open

### BUG-027: Stored Unsanitized `<script>` Tags in Student Profile Fields
- **Severity:** P2 — Medium
- **Affected module / role:** Input Validation / XSS Protection
- **Page URL / Endpoint:** `PUT /api/v1/students/profile` & `GET /api/v1/students/profile`
- **Actual result:** Submitting `{"city": "<script>alert('xss')</script>"}` returned `HTTP 200` and persisted raw script markup verbatim.
- **Supporting evidence:** `qa_backend_results.json` (`QA-SEC-XSS-STORED`).
- **Recommended fix:** Sanitize/strip HTML tags on server-side string inputs via Pydantic validators.
- **Current status:** Open

### BUG-028: `SystemAuditLog` Never Populated (`0` Rows After Admin Actions)
- **Severity:** P2 — Medium
- **Affected module / role:** Logging & Audit / Super Admin
- **Page URL / Endpoint:** `GET /api/v1/admin/audit-logs/system`
- **Actual result:** Returned `HTTP 200` with `[]` (`0` rows) even after Institute creation, Company code generation/approval, and Fraud resolution; UI `/admin/logs` also queries legacy `AuditLog` instead.
- **Supporting evidence:** `qa_backend_results.json` (`QA-SA-SYSAUDIT`).
- **Recommended fix:** Emit `SystemAuditLog` entries on all privileged mutations (`admin.py`, `institute.py`, `workflows.py`, `fraud.py`) or unify audit logging.
- **Current status:** Open

### BUG-029: `AutomationEngine.on_assessment_completed` and `on_job_posted` Crash on Execution
- **Severity:** P2 — Medium
- **Affected module / role:** Agentic Automation / Backend Services
- **Page URL / Endpoint:** `backend/app/services/automation_engine.py`
- **Actual result:** Direct execution crashed: `on_assessment_completed` raised `TypeError: 'type' is an invalid keyword argument for Notification`; `on_job_posted` raised `AttributeError: type object 'Student' has no attribute 'cgpa'`. Also `on_assessment_completed`, `on_job_posted`, `on_interview_completed` are not wired in API routes.
- **Supporting evidence:** `task-8728` command output.
- **Recommended fix:** Fix field names (`Student.current_cgpa`, remove `Notification.type`), add tests, and wire safely behind non-blocking background tasks.
- **Current status:** Open

### BUG-030: `AIRecruiterAssistantService` Calls Non-Existent `ai.generate()` + Static `ai-dashboard` Fallbacks
- **Severity:** P2 — Medium
- **Affected module / role:** Recruiter AI Suite / Recruiter
- **Page URL / Endpoint:** `POST /api/v1/companies/ai-assistant/chat`, `GET /api/v1/companies/ai-dashboard`
- **Actual result:** `ai_recruiter_assistant.py` calls `self.ai.generate(...)` (method on `AIRouter` is `generate_text`), forcing exception fallback; `ai-dashboard` returns hardcoded trend/forecast arrays.
- **Supporting evidence:** Code audit (`backend/app/services/ai_recruiter_assistant.py`, `backend/app/api/enterprise_recruiter.py`).
- **Recommended fix:** Call `generate_text()` and compute real DB aggregations for AI dashboard series.
- **Current status:** Open

### BUG-031: `FraudDetectionEngine.scan_student_profile` References Non-Existent `Project.github_url`
- **Severity:** P2 — Medium
- **Affected module / role:** Fraud Detection / Super Admin
- **Page URL / Endpoint:** `POST /api/v1/admin/fraud-detection/scan/{student_id}` (`backend/app/services/fraud_detection_engine.py`)
- **Actual result:** Succeeds only when student has 0 projects; if a student has any `Project`, accessing `p.github_url` (model has `Project.url`) raises `AttributeError` -> HTTP 500.
- **Supporting evidence:** Code inspection of `student.py` (`Project.url`) vs `fraud_detection_engine.py` (`Project.github_url`).
- **Recommended fix:** Update `fraud_detection_engine.py` to use `Project.url`.
- **Current status:** Open

### BUG-032: Logged-In Recruiter Visiting `/` Redirected to `/login` + Hardcoded `localhost:8000` in Calendar iCal Link
- **Severity:** P2 — Medium
- **Affected module / role:** Frontend Routing & Deployment / Recruiter
- **Page URL / Endpoint:** `/` (`frontend/src/app/page.tsx`) and `/recruiter/calendar` (`frontend/src/app/(dashboard)/recruiter/calendar/page.tsx:69`)
- **Actual result:** Logged-in Recruiter visiting `/` lands on `/login`; `/recruiter/calendar` renders `<a href="http://localhost:8000/api/v1/companies/calendar/export.ics">`, which also leaks `'http://localhost'` into Vercel chunk `2b9_yiad8f-sa.js`.
- **Supporting evidence:** `qa_playwright_results.json` (`recruiter-root -> /login`, `icsHref`); `task-8664` chunk check.
- **Recommended fix:** Handle `user.role === "recruiter"` in `RootPage` (`page.tsx`), and build calendar export link using `getFileUrl` / `API_BASE_URL`.
- **Current status:** Open

### BUG-033: Super Admin Active Campus Tenancies Table Horizontally Clipped at `1366x768`
- **Severity:** P2 — Medium
- **Affected module / role:** UI/UX / Super Admin
- **Page URL / Endpoint:** `/admin`
- **Actual result:** At `1366x768`, the right `ACTION` column (Edit button) inside the `ACTIVE CAMPUS TENANCIES` card is clipped horizontally.
- **Supporting evidence:** Screenshot `docs/qa/evidence/admin_dashboard.png`.
- **Recommended fix:** Wrap the table in `overflow-x-auto` or adjust column widths/padding.
- **Current status:** Open

### BUG-034: Render Database Configuration Mismatch, Empty Alembic Migrations & Unpinned Backend Dependencies
- **Severity:** P2 — Medium
- **Affected module / role:** Database & Deployment / Ops
- **Page URL / Endpoint:** Render service, `database/migrations/versions/`, `backend/requirements.txt`
- **Actual result:** Live Render service seeded fresh `2026-12-13` data (not existing Neon dataset), `database/migrations/versions/` contains 0 Alembic revisions, and `requirements.txt` uses open `>=` ranges instead of pinned versions.
- **Supporting evidence:** Render `/admin/institutes` `created_at` check + directory/file audit.
- **Recommended fix:** Verify `DATABASE_URL` in Render Environment points to Neon, initialize Alembic revisions, and generate a pinned `requirements.lock` / exact pins.
- **Current status:** Open

### BUG-035: `PUT /students/profile` Ignores Skills & Student Dashboard Lacks Skills/Projects Editor + Empty Coach Query Accepted
- **Severity:** P2 — Medium
- **Affected module / role:** Student Profile & AI Coach / Student
- **Page URL / Endpoint:** `/student`, `PUT /api/v1/students/profile`, `POST /api/v1/coach/chat`
- **Actual result:** `PUT /students/profile` does not save `skills`; `/student` only edits `full_name` and `current_cgpa`; `POST /coach/chat` with `{"query": ""}` returns `HTTP 200` mock reply instead of `400/422`.
- **Supporting evidence:** `student_mobile_390x844.png`, `backend/app/api/student.py`, `qa_backend_part3.json` (`QA-COACH-EMPTY`).
- **Recommended fix:** Add Skills/Projects update endpoints/UI and validate non-empty `query` (`min_length=1`) on `AIChatRequest`.
- **Current status:** Open

---

## P3 — Low Bugs (3)

### BUG-036: `GlobalSearchModal` `Ctrl+K` Shortcut Fails to Open Modal
- **Severity:** P3 — Low
- **Affected module / role:** Global Navigation / All Roles
- **Page URL / Endpoint:** `frontend/src/components/GlobalSearchModal.tsx`
- **Actual result:** Pressing `Ctrl+K` in Playwright yielded `0` search inputs because the `Ctrl+K` open handler branch is empty (`// Open signal`).
- **Supporting evidence:** `qa_playwright_results.json` (`Ctrl+K opens GlobalSearchModal: 0`).
- **Recommended fix:** Lift modal open state into `DashboardLayout` or dispatch a custom event/callback when `Ctrl+K` is pressed while closed.
- **Current status:** Open

### BUG-037: Orphan Student Route `/student/gamification` Missing from Sidebar Navigation
- **Severity:** P3 — Low
- **Affected module / role:** Navigation / Student
- **Page URL / Endpoint:** `/student/gamification` (`frontend/src/app/(dashboard)/layout.tsx`)
- **Actual result:** Page works and renders gamification XP/leaderboard, but is unreachable from the Student sidebar `navItems`.
- **Supporting evidence:** Frontend inventory + Playwright visit (`student_gamification.png`).
- **Recommended fix:** Add a navigation link to `/student/gamification` in `DashboardLayout`.
- **Current status:** Open

### BUG-038: Minor Visual Defects — `/logo.png` White Background Box & CGPA `0 Students` Stub Pill
- **Severity:** P3 — Low
- **Affected module / role:** UI Cosmetics / Public & Institute Admin
- **Page URL / Endpoint:** `/login`, `/institute`
- **Actual result:** `/logo.png` has a white square box on dark auth card; `CGPA Distribution Overview` renders a small green rounded pill width on `0 Students` rows (`institute_dashboard.png`).
- **Supporting evidence:** Deployed browser report & `docs/qa/evidence/institute_dashboard.png`.
- **Recommended fix:** Use transparent-background logo asset and set bar `width: 0%` with hidden fill when count is `0`.
- **Current status:** Open
