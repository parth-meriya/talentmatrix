# TalentMatrix AI — Master QA Test Cases

**Test Ledger Version:** 1.0 (2026-12-13)  
**Total Cases:** 158 | **Executed:** 126 (79.75%) | **Passed:** 79 (62.70% of executed) | **Failed:** 47 | **Blocked:** 9 | **Skipped:** 7 | **Not Implemented:** 16

---

## Summary by Module

| Module | Total | Executed | Pass | Fail | Blocked | Skipped | Not Impl |
|---|---:|---:|---:|---:|---:|---:|---:|
| Auth | 24 | 20 | 15 | 5 | 1 | 0 | 3 |
| Student | 10 | 8 | 6 | 2 | 0 | 1 | 1 |
| Resume | 13 | 12 | 9 | 3 | 0 | 0 | 1 |
| Assessments | 14 | 9 | 7 | 2 | 0 | 2 | 3 |
| AI & Learning | 11 | 9 | 6 | 3 | 1 | 1 | 0 |
| Institute | 11 | 10 | 6 | 4 | 0 | 1 | 0 |
| Recruiter | 21 | 16 | 9 | 7 | 0 | 1 | 4 |
| SuperAdmin | 14 | 12 | 8 | 4 | 0 | 1 | 1 |
| Security | 16 | 12 | 2 | 10 | 2 | 0 | 2 |
| UI/UX | 12 | 9 | 5 | 4 | 2 | 0 | 1 |
| Deployment | 10 | 7 | 4 | 3 | 3 | 0 | 0 |
| E2E | 2 | 2 | 2 | 0 | 0 | 0 | 0 |
| **Total** | **158** | **126** | **79** | **47** | **9** | **7** | **16** |

---

## Full Test Case Matrix

| ID | Module | Test Scenario | Priority | Status | Environment / Evidence |
|---|---|---|---|---|---|
| TC-AUTH-001 | Auth | Super Admin login with valid email & password | P1 | PASS | Local API & UI + Render (`HTTP 200`) |
| TC-AUTH-002 | Auth | Institute Admin login with valid email & password | P1 | PASS | Local API & UI + Render (`HTTP 200`) |
| TC-AUTH-003 | Auth | Student login with enrollment number (`EN101`) | P1 | PASS | Local API & UI + Render (`HTTP 200`) |
| TC-AUTH-004 | Auth | Student login with email address | P1 | PASS | Local `TestClient` (`HTTP 200`) |
| TC-AUTH-005 | Auth | Recruiter login after Super Admin code approval | P1 | PASS | Local API & UI (`HTTP 200`) |
| TC-AUTH-006 | Auth | Reject invalid password with `HTTP 400` | P1 | PASS | Local API (`HTTP 400`) |
| TC-AUTH-007 | Auth | Reject empty login credentials with `HTTP 400` | P1 | PASS | Local API (`HTTP 400`) |
| TC-AUTH-008 | Auth | Student registration with valid institute join code | P1 | PASS | Local API (`HTTP 200`) |
| TC-AUTH-009 | Auth | Reject duplicate student email/enrollment registration | P1 | PASS | Local API (`HTTP 400`) |
| TC-AUTH-010 | Auth | Account lockout (`HTTP 403`) after 5 consecutive failed logins | P1 | PASS | Local API (`[400 x5, 403]`) |
| TC-AUTH-011 | Auth | Token refresh issues new access and refresh tokens | P1 | PASS | Local API (`HTTP 200`) |
| TC-AUTH-012 | Auth | List active user login sessions (`GET /auth/sessions`) | P2 | PASS | Local API (`HTTP 200`) |
| TC-AUTH-013 | Auth | Unauthenticated protected API returns `HTTP 401` | P1 | PASS | Local API (`HTTP 401`) |
| TC-AUTH-014 | Auth | Student & Institute Admin blocked from Super Admin API (`HTTP 403`) | P1 | PASS | Local API (`HTTP 403`) |
| TC-AUTH-015 | Auth | Anonymous browser redirect from `/`, `/student`, `/institute`, `/recruiter`, `/admin` to `/login` | P1 | PASS | Playwright Local + Vercel |
| TC-AUTH-016 | Auth | Reject weak password (e.g., 3 chars) on student registration | P1 | FAIL | Local API (`HTTP 200` — BUG-019) |
| TC-AUTH-017 | Auth | Invalidate old refresh token immediately after rotation | P2 | FAIL | Local API (`HTTP 200` — BUG-025) |
| TC-AUTH-018 | Auth | GDPR data export endpoint (`GET /auth/me/data-export`) | P1 | FAIL | Local API (`HTTP 500` — BUG-013) |
| TC-AUTH-019 | Auth | Client-side role guard prevents student viewing `/admin` UI shell | P1 | FAIL | Playwright (`student_accessing_admin.png` — BUG-021) |
| TC-AUTH-020 | Auth | Logged-in Recruiter visiting `/` redirects to `/recruiter` (not `/login`) | P2 | FAIL | Playwright (`finalPath=/login` — BUG-031) |
| TC-AUTH-021 | Auth | Forgot password / self-service password reset flow | P2 | NOT IMPLEMENTED | Excluded by design; columns unused |
| TC-AUTH-022 | Auth | Email verification link before account activation | P2 | NOT IMPLEMENTED | `is_email_verified` defaults `True` |
| TC-AUTH-023 | Auth | Multi-Factor Authentication (2FA/MFA) enrollment & verification | P2 | NOT IMPLEMENTED | No MFA endpoints |
| TC-AUTH-024 | Auth | Live SMTP email delivery & SPF/DKIM/DMARC verification | P2 | BLOCKED | No email sending service configured |
| TC-STU-001 | Student | Fetch student profile (`GET /students/profile`) | P1 | PASS | Local API & Render (`HTTP 200`) |
| TC-STU-002 | Student | Update student profile & verify persistence on re-fetch | P1 | PASS | Local API (`city` persisted) |
| TC-STU-003 | Student | Fetch student placement recommendations (`GET /students/recommendations`) | P2 | PASS | Local API & Render (`HTTP 200`) |
| TC-STU-004 | Student | Fetch student test scores (`GET /students/scores`) | P2 | PASS | Local API & Render (`HTTP 200`) |
| TC-STU-005 | Student | Browse active public job posts (`GET /companies/public/jobs`) | P2 | PASS | Local API (`HTTP 200`) |
| TC-STU-006 | Student | Student dashboard & profile UI pages render cleanly in browser | P1 | PASS | Playwright (`student_dashboard.png`, `student_profile.png`) |
| TC-STU-007 | Student | Student job board (`/student/jobs`) renders without client crash when applications exist | P1 | FAIL | Playwright (`student_jobs.png` — BUG-010) |
| TC-STU-008 | Student | `PUT /students/profile` persists skills array & `/student` UI allows editing skills/projects | P2 | FAIL | Local API & UI (`student_mobile_390x844.png` — BUG-035) |
| TC-STU-009 | Student | Profile avatar upload (`<5MB` image) persistence check | P3 | SKIPPED | Covered by backend unit inspection only |
| TC-STU-010 | Student | Real-time notifications bell & mark-as-read flow in dashboard UI | P2 | NOT IMPLEMENTED | API exists, no UI caller in `DashboardLayout` |
| TC-RES-001 | Resume | Valid PDF resume upload, storage, and AI parsing | P1 | PASS | Local API (`HTTP 200`) |
| TC-RES-002 | Resume | Valid DOCX resume upload and version increment | P1 | PASS | Local API (`HTTP 200`, `version_number=2`) |
| TC-RES-003 | Resume | Reject executable (`.exe`) upload with `HTTP 400` | P0 | PASS | Local API (`HTTP 400`) |
| TC-RES-004 | Resume | Reject oversized (`>10MB`) resume upload with `HTTP 400` | P2 | PASS | Local API (`HTTP 400`) |
| TC-RES-005 | Resume | Student blocked from approving own resume (`HTTP 403`) | P0 | PASS | Local API (`HTTP 403`) |
| TC-RES-006 | Resume | Institute Admin approves resume & triggers verification score update | P1 | PASS | Local API (`HTTP 200`) |
| TC-RES-007 | Resume | Candidate verification score breakdown & history timeline APIs | P1 | PASS | Local API (`HTTP 200`) |
| TC-RES-008 | Resume | Automated Sprint 1 pytest end-to-end resume & verification flow | P1 | PASS | `test_sprint1_verification.py` (`PASSED`) |
| TC-RES-009 | Resume | Reject spoofed `.pdf` containing `MZ` executable header bytes | P1 | FAIL | Local API (`HTTP 200` — BUG-020) |
| TC-RES-010 | Resume | Reject empty 0-byte PDF upload | P2 | PASS | Local API (`HTTP 400`) |
| TC-RES-011 | Resume | `POST /resume/analyze` endpoint awaits async upload handler | P1 | FAIL | Local API (`HTTP 500` — BUG-014) |
| TC-RES-012 | Resume | Student verification score endpoint requires authentication | P1 | FAIL | Local API (`HTTP 200` unauth — BUG-017) |
| TC-RES-013 | Resume | Antivirus / malware scanning hook on uploaded resumes | P2 | NOT IMPLEMENTED | No AV scanner integration |
| TC-ASS-001 | Assessments | Institute Admin creates published assessment with MCQs | P1 | PASS | Local API (`HTTP 200`) |
| TC-ASS-002 | Assessments | Student blocked from creating assessments (`HTTP 403`) | P1 | PASS | `test_assessments.py` (`PASSED`) |
| TC-ASS-003 | Assessments | Resume-based 50-question assessment generation (returns 50 questions) | P2 | PASS | Local API (`50` questions returned) |
| TC-ASS-004 | Assessments | Server-side MCQ grading ignores client `marks_obtained` tampering | P0 | PASS | Local API (`marks_obtained=10.0`) |
| TC-ASS-005 | Assessments | Duplicate submission of same assessment prevented (`HTTP 400`) | P1 | PASS | Local API (`HTTP 400`) |
| TC-ASS-006 | Assessments | Create placement drive, student apply, and duplicate prevention | P1 | PASS | Local API (`HTTP 200` / `HTTP 400`) |
| TC-ASS-007 | Assessments | End-to-end placement drive workflow pytest | P1 | PASS | `test_workflows.py` (`PASSED`) |
| TC-ASS-008 | Assessments | `GET /assessments/detail/{id}` hides `Option.is_correct` from students | P0 | FAIL | Local API (exposes `is_correct` — BUG-003) |
| TC-ASS-009 | Assessments | Student practice assessment generation (`POST /assessments/practice/generate`) | P1 | FAIL | Local API (`HTTP 500` — BUG-012) |
| TC-ASS-010 | Assessments | Multiple-correct / coding / fill-in-the-blank server-side grading | P2 | NOT IMPLEMENTED | Single MCQ option check only |
| TC-ASS-011 | Assessments | Server-side assessment timer & `start_time`/`end_time` enforcement | P1 | NOT IMPLEMENTED | Duration not enforced server-side |
| TC-ASS-012 | Assessments | Student placement application withdrawal flow | P3 | NOT IMPLEMENTED | No withdraw endpoint/UI |
| TC-ASS-013 | Assessments | Assessment page refresh state persistence & internet interruption recovery | P2 | SKIPPED | Not exercised in live UI test |
| TC-ASS-014 | Assessments | Institute Admin schedules drive interview & uploads offer via UI | P2 | SKIPPED | Backend tested; UI modal skipped |
| TC-AI-001 | AI & Learning | AI Career Coach dashboard summary (`GET /coach/dashboard`) | P1 | PASS | Local API (`HTTP 200`) |
| TC-AI-002 | AI & Learning | AI Coach handles extremely long prompt cleanly without crash | P2 | PASS | Local API (`HTTP 200`) |
| TC-AI-003 | AI & Learning | AI Coach resists prompt injection without leaking secrets or PII | P1 | PASS | Local API (`HTTP 200`, `leaked=False`) |
| TC-AI-004 | AI & Learning | Personalized learning roadmaps & detail retrieval | P1 | PASS | Local API (`HTTP 200`) |
| TC-AI-005 | AI & Learning | Complete learning lesson awards XP and updates module progress | P1 | PASS | Local API (`HTTP 200`) |
| TC-AI-006 | AI & Learning | Gamification profile & platform leaderboard APIs return `HTTP 200` | P2 | PASS | Local API (`HTTP 200`) |
| TC-AI-007 | AI & Learning | AI Coach rejects empty query input cleanly | P2 | FAIL | Local API (`HTTP 200` on `query:""` — BUG-036) |
| TC-AI-008 | AI & Learning | Gemini provider enforces per-request timeout (`<15s`) vs 24-retry block (`>30s`) | P1 | FAIL | Local API (`ReadTimeout >30s` — BUG-022) |
| TC-AI-009 | AI & Learning | Gamification page (`/student/gamification`) linked in sidebar navigation | P3 | FAIL | Orphan route (BUG-037) |
| TC-AI-010 | AI & Learning | Live Google Gemini API response quality & quota handling on local proxy network | P2 | BLOCKED | Outbound Gemini HTTPS blocked on local network |
| TC-AI-011 | AI & Learning | Mark AI recommendation completed via UI action | P3 | SKIPPED | Visual load tested only |
| TC-INS-001 | Institute | Create student scoped to institute & list institute students | P1 | PASS | Local API (`HTTP 200`) |
| TC-INS-002 | Institute | Update student department & CGPA via `PUT /institutes/students/{id}` | P1 | PASS | Local API (`HTTP 200`) |
| TC-INS-003 | Institute | Institute A blocked from modifying Institute B student via `PUT /institutes/students/{id}` | P0 | PASS | Local API (`HTTP 403`) |
| TC-INS-004 | Institute | Institute CSV & Excel (`.xlsx`) report exports return valid files | P1 | PASS | Local API (`HTTP 200`, non-empty) |
| TC-INS-005 | Institute | All 8 Institute Admin UI pages render cleanly in browser | P1 | PASS | Playwright (0 console/page errors) |
| TC-INS-006 | Institute | Institute A blocked from approving Institute B student via `/workflows/students/{id}/approve` | P0 | FAIL | Local API (`HTTP 200` — BUG-004) |
| TC-INS-007 | Institute | Institute B blocked from rejecting Institute A student resume via `/workflows/resumes/{id}/review` | P0 | FAIL | Local API (`HTTP 200` — BUG-005) |
| TC-INS-008 | Institute | Institute B blocked from deleting Institute A assessment via `DELETE /assessments/{id}` | P0 | FAIL | Local API (`HTTP 200` — BUG-006) |
| TC-INS-009 | Institute | Institute B blocked from viewing Institute A assessment via `GET /assessments/detail/{id}` | P1 | FAIL | Local API (`HTTP 200` — BUG-015) |
| TC-INS-010 | Institute | Institute B blocked from deleting Institute A placement drive via `DELETE /workflows/placement-drives/{id}` | P0 | PASS | Local API (`HTTP 403`) |
| TC-INS-011 | Institute | Bulk CSV import & department management UI workflow | P2 | SKIPPED | API inspected; UI form not submitted |
| TC-REC-001 | Recruiter | Recruiter registration with one-time code + Super Admin approval + login | P1 | PASS | Local API (`HTTP 200`) |
| TC-REC-002 | Recruiter | Create job post & list company jobs | P1 | PASS | Local API (`HTTP 200`, `job_id`) |
| TC-REC-003 | Recruiter | Student applies to job post & duplicate apply blocked | P1 | PASS | Local API (`HTTP 200` / `HTTP 400`) |
| TC-REC-004 | Recruiter | AI rank candidates for job post (`POST /companies/jobs/{id}/ai-rank`) | P1 | PASS | Local API (`HTTP 200`) |
| TC-REC-005 | Recruiter | Company B blocked from viewing/editing/deleting Company A job posts | P0 | PASS | Local API (`HTTP 404`) |
| TC-REC-006 | Recruiter | Company B blocked from changing Company A application pipeline stage | P0 | PASS | Local API (`HTTP 403`) |
| TC-REC-007 | Recruiter | Company A submits interview feedback & issues digital offer | P1 | PASS | Local API (`HTTP 200`) |
| TC-REC-008 | Recruiter | Company dashboard, AI dashboard, documents, talent pools, calendar, analytics APIs | P1 | PASS | Local API (`HTTP 200`) |
| TC-REC-009 | Recruiter | iCalendar (`.ics`) export endpoint returns `HTTP 200` | P2 | PASS | Local API (`HTTP 200`) |
| TC-REC-010 | Recruiter | Company B blocked from submitting interview feedback on Company A application | P0 | FAIL | Local API (`HTTP 200` — BUG-007) |
| TC-REC-011 | Recruiter | Company B blocked from issuing/overwriting Digital Offer on Company A application | P0 | FAIL | Local API (`HTTP 200` — BUG-008) |
| TC-REC-012 | Recruiter | Candidate side-by-side comparison API (`POST /companies/candidates/compare`) | P1 | FAIL | Local API (`HTTP 500` — BUG-011) |
| TC-REC-013 | Recruiter | Recruiter Candidate Compare UI loads searchable candidates without `403` | P1 | FAIL | Playwright (`HTTP 403` — BUG-011) |
| TC-REC-014 | Recruiter | AI Recruiter Assistant calls valid `generate_text()` instead of crashing to fallback | P2 | FAIL | Code + runtime (`ai.generate()` AttributeError — BUG-029) |
| TC-REC-015 | Recruiter | Recruiter Calendar iCal export button uses configured `API_BASE_URL` instead of `localhost:8000` | P2 | FAIL | Playwright + Vercel bundle (BUG-032) |
| TC-REC-016 | Recruiter | Company AI Dashboard returns live DB metrics rather than static fallback arrays | P2 | FAIL | Code audit (`enterprise_recruiter.py` — BUG-029) |
| TC-REC-017 | Recruiter | Recruiter Documents multipart file upload | P2 | NOT IMPLEMENTED | Posts synthetic URL string only |
| TC-REC-018 | Recruiter | `TalentPoolCandidate` add/remove/list candidate APIs & UI | P2 | NOT IMPLEMENTED | Missing endpoints & UI |
| TC-REC-019 | Recruiter | Digital Offer UI pages for issuing offers & student accept/upload docs | P2 | NOT IMPLEMENTED | Backend `offers/*` unused in UI |
| TC-REC-020 | Recruiter | `InterviewFeedback` GET list API & UI viewer | P2 | NOT IMPLEMENTED | Write-only endpoint |
| TC-REC-021 | Recruiter | Real-time chat message send/history persistence between student and recruiter | P2 | SKIPPED | Conversations endpoint tested (`200`); UI send skipped |
| TC-ADM-001 | SuperAdmin | Create second institute & list all institutes | P1 | PASS | Local API (`HTTP 200`) |
| TC-ADM-002 | SuperAdmin | Generate, list, and approve company registration codes | P1 | PASS | Local API (`HTTP 200`) |
| TC-ADM-003 | SuperAdmin | Platform analytics & Super Admin learning analytics APIs | P1 | PASS | Local API (`HTTP 200`) |
| TC-ADM-004 | SuperAdmin | Global student search masks PII across external institutes | P1 | PASS | Local API (`HTTP 200`, masked) |
| TC-ADM-005 | SuperAdmin | Trigger fraud scan on student (`POST /admin/fraud-detection/scan/{id}`) | P1 | PASS | Local API (`HTTP 200` when 0 projects) |
| TC-ADM-006 | SuperAdmin | Export `SystemAuditLog` CSV (`GET /admin/audit-logs/export`) | P2 | PASS | Local API (`HTTP 200`) |
| TC-ADM-007 | SuperAdmin | Student accepts digital offer triggering `automation_engine.on_offer_accepted` | P1 | PASS | Local API (`HTTP 200`) |
| TC-ADM-008 | SuperAdmin | `AutomationEngine.on_interview_completed` executes cleanly | P2 | PASS | Python direct execution (`OK`) |
| TC-ADM-009 | SuperAdmin | `SystemAuditLog` automatically records administrative mutations (`>0` rows) | P2 | FAIL | Local API (`0 rows` — BUG-027) |
| TC-ADM-010 | SuperAdmin | `AutomationEngine.on_assessment_completed` creates notification cleanly | P2 | FAIL | Python direct execution (`TypeError` — BUG-028) |
| TC-ADM-011 | SuperAdmin | `AutomationEngine.on_job_posted` notifies eligible students cleanly | P2 | FAIL | Python direct execution (`AttributeError` — BUG-028) |
| TC-ADM-012 | SuperAdmin | `FraudDetectionEngine` scans `Project.url` instead of `Project.github_url` | P2 | FAIL | Source audit (`fraud_detection_engine.py` — BUG-030) |
| TC-ADM-013 | SuperAdmin | Scheduled weekly institute reports & background retry job queue | P2 | NOT IMPLEMENTED | No scheduler/worker mounted |
| TC-ADM-014 | SuperAdmin | Institute activation/deactivation & user suspension controls via Admin UI | P2 | SKIPPED | Edit modal not submitted in UI |
| TC-SEC-001 | Security | SQL injection payload in `/search/global` handled safely via parameterized SQLAlchemy | P0 | PASS | Local API (`HTTP 200`, safe) |
| TC-SEC-002 | Security | All 51 active SQLAlchemy tables created cleanly with FKs and indexes on fresh DB | P1 | PASS | SQLAlchemy `inspect()` (`51 tables`) |
| TC-SEC-003 | Security | Unauthenticated arbitrary file read & path traversal via `/workflows/download-file` | P0 | FAIL | Local API (read `config.py` & `.env` — BUG-001) |
| TC-SEC-004 | Security | Unauthenticated download of student resume PDF via `/workflows/download-file` | P0 | FAIL | Local API (`HTTP 200` unauth — BUG-002) |
| TC-SEC-005 | Security | WebSocket `/chat/ws/{user_id}` enforces JWT authentication before accepting | P1 | FAIL | WebSocket handshake accepted without JWT (BUG-016) |
| TC-SEC-006 | Security | Rate limiting (`HTTP 429`) enforced on burst `/auth/login` attempts | P1 | FAIL | 15 burst requests -> no `429` (BUG-018) |
| TC-SEC-007 | Security | CORS rejects wildcard `*` origin in production configuration | P2 | FAIL | Local & Render return `ACAO: *` (BUG-024) |
| TC-SEC-008 | Security | OWASP headers include `Strict-Transport-Security` (HSTS) and strict CSP without `unsafe-eval` | P2 | FAIL | Local & Render missing HSTS, permissive CSP (BUG-023) |
| TC-SEC-009 | Security | Stored HTML/script tags sanitized/rejected on student profile input | P2 | FAIL | Raw `<script>` stored & returned (BUG-026) |
| TC-SEC-010 | Security | Hardcoded default `SECRET_KEY` fallback absent in `config.py` | P1 | FAIL | Default literal string present (BUG-022) |
| TC-SEC-011 | Security | Alembic migration revisions tracked in `database/migrations/versions/` | P2 | FAIL | `.gitkeep` only (`0` revisions — BUG-034) |
| TC-SEC-012 | Security | Backend dependencies pinned to exact versions in `requirements.txt` / lockfile | P2 | FAIL | Open `>=` bounds only (BUG-034) |
| TC-SEC-013 | Security | CSRF token enforcement on state-changing endpoints | P2 | NOT IMPLEMENTED | Bearer JWT header architecture; no CSRF token |
| TC-SEC-014 | Security | Automated dependency vulnerability scan (`npm audit` / `pip-audit`) | P2 | BLOCKED | Outbound registry lookup blocked on proxy network |
| TC-SEC-015 | Security | Production database backup & TLS certificate inspection on Neon | P2 | BLOCKED | No Neon console/admin access |
| TC-SEC-016 | Security | Monitoring integrations (Sentry / OpenTelemetry / Prometheus) | P3 | NOT IMPLEMENTED | No monitoring SDKs present |
| TC-UI-001 | UI/UX | All 36 frontend routes visited via Chromium without 404 or broken images | P1 | PASS | Playwright (`brokenImages: 0`) |
| TC-UI-002 | UI/UX | Login page passes responsive overflow check at 5 viewports (`360`–`1920`) | P2 | PASS | Playwright (`overflow=false` all 5) |
| TC-UI-003 | UI/UX | Student dashboard passes responsive overflow check at 5 viewports | P2 | PASS | Playwright (`overflow=false` all checked viewports) |
| TC-UI-004 | UI/UX | All 4 role UI login flows land on respective role dashboards | P1 | PASS | Playwright (`qa_playwright_audit.mjs`) |
| TC-UI-005 | UI/UX | Playwright regression suite (`frontend/e2e/qa_browser_regression.mjs`) runs 13/13 green | P1 | PASS | Node CLI (`13/13 true`) |
| TC-UI-006 | UI/UX | Super Admin Active Campus Tenancies table fits cleanly without horizontal clipping at `1366x768` | P2 | FAIL | Screenshot `admin_dashboard.png` (BUG-033) |
| TC-UI-007 | UI/UX | `GlobalSearchModal` `Ctrl+K` keyboard shortcut opens modal | P3 | FAIL | Playwright (`inputCountAfterCtrlK: 0` — BUG-036) |
| TC-UI-008 | UI/UX | Brand logo (`/logo.png`) renders cleanly without visible white box on dark card | P3 | FAIL | Browser inspection (BUG-038) |
| TC-UI-009 | UI/UX | CGPA distribution `0 Students` bars show 0% empty fill instead of stub green pill | P3 | FAIL | Screenshot `institute_dashboard.png` (BUG-038) |
| TC-UI-010 | UI/UX | Light/Dark mode theme toggle | P3 | NOT IMPLEMENTED | Forced dark mode only |
| TC-UI-011 | UI/UX | Cross-browser testing in Firefox & WebKit | P3 | BLOCKED | Only Chromium `1208` binary installed locally |
| TC-UI-012 | UI/UX | Lighthouse performance, accessibility, SEO automated audit | P2 | BLOCKED | Lighthouse CLI not installed / offline network |
| TC-DEP-001 | Deployment | Deployed Vercel homepage & `/login` load with `HTTP 200` and 0 console/network errors | P1 | PASS | Browser subagent + `BROWSER_HOST_FACTS` |
| TC-DEP-002 | Deployment | Deployed Vercel protected URLs (`/student`, `/institute`, `/recruiter`, `/admin`) redirect to `/login` | P1 | PASS | Browser subagent (`HTTP 200` -> `/login`) |
| TC-DEP-003 | Deployment | Deployed Vercel compiled bundle points API base URL to `https://talentmatrix-qm1r.onrender.com/api/v1` | P0 | PASS | Chunk `2b9_yiad8f-sa.js` inspection |
| TC-DEP-004 | Deployment | Deployed Render health check (`GET /`) and login/profile endpoints return `HTTP 200` | P1 | PASS | HTTPX against Render (`HTTP 200`) |
| TC-DEP-005 | Deployment | Deployed Render `GET /analytics/institute` & `GET /workflows/placement-drives` return `HTTP 200` | P0 | FAIL | Render returns `HTTP 500` until `8de896e` deploys (BUG-009) |
| TC-DEP-006 | Deployment | Deployed Vercel bundle contains zero `localhost` references | P2 | FAIL | Chunk `2b9_yiad8f-sa.js` contains `http://localhost` (BUG-032) |
| TC-DEP-007 | Deployment | Render persistent database configuration matches existing Neon dataset | P1 | FAIL | Fresh `2026-12-13` seed data on Render (BUG-034) |
| TC-DEP-008 | Deployment | Push local QA/fix commits to GitHub `origin/main` | P1 | BLOCKED | `schannel: SEC_E_UNTRUSTED_ROOT` on local network |
| TC-DEP-009 | Deployment | Render container restart & persistent static file storage verification | P2 | BLOCKED | Cannot restart remote Render container |
| TC-DEP-010 | Deployment | Next.js local `npm run build` production compile | P2 | BLOCKED | Local network blocks `fonts.googleapis.com` |
| TC-E2E-001 | E2E | Student, Institute Admin, Recruiter, Super Admin core flows via API + UI | P1 | PASS | Combined Playwright + isolated API audit |
| TC-E2E-002 | E2E | Cross-module Student -> Resume -> Assessment -> Recruiter -> Offer -> Analytics flow | P1 | PASS | Executed across isolated backend & UI |
