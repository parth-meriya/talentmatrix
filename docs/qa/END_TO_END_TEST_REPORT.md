# TalentMatrix AI — End-to-End User Journeys Report (Phase 18)

**Test Environment:** Isolated Local Full-Stack Environment (`http://localhost:3000` + `http://127.0.0.1:8000/api/v1` with isolated `qa_local.db`) using synthetic test accounts (`EN101`, `QA-EN-9001`, `inst_admin@technology.edu`, `ia_beta@beta.edu`, `hr1@alphatech.com`, `hr2@omegasystems.com`, `admin@talentmatrix.com`).

---

## Journey 1: Student End-to-End Flow
**Path Tested:** Register → Login → Complete Profile → Upload Resume → Receive Analysis → Complete Assessment → View Verification Score → Receive Roadmap → Apply for Placement & Job

| Step | Action | Outcome | Notes |
|---|---|---|---|
| 1 | Register via `/auth/register/student` (`TECH-01`) | **PASS** | Created `qa_student_1` (weak password `"123"` accepted — `BUG-019`) |
| 2 | Login via `/login` UI (`EN101`) | **PASS** | Redirected cleanly to `/student` |
| 3 | Update profile (`PUT /students/profile`) | **PASS (partial)** | `city` persisted; `skills` ignored by API & missing in `/student` UI (`BUG-035`) |
| 4 | Upload PDF & DOCX resumes (`POST /resume/upload`) | **PASS** | Versions `#1`, `#2` saved with `parsed_data` (`POST /resume/analyze` failed `500` — `BUG-014`) |
| 5 | Complete Institute MCQ Assessment (`POST /assessments/submit/{id}`) | **PASS** | Graded server-side (`10.0/10.0`); `is_correct` leaked prior to submit (`BUG-003`); practice generator `500` (`BUG-012`) |
| 6 | View Verification Score (`GET /verification`) & History | **PASS** | Weighted composite score updated after resume approval & exam submit |
| 7 | Fetch Learning Roadmap & Complete Lesson (`POST /learning/lessons/{id}/complete`) | **PASS** | XP awarded and module progress incremented |
| 8 | Apply to Campus Placement Drive & Public Job | **PASS (API) / FAIL (UI)** | API apply succeeded, but `/student/jobs` UI crashed (`BUG-010`) |

---

## Journey 2: Institute Admin End-to-End Flow
**Path Tested:** Login → Create Student → Update Department/CGPA → Review Resume → Create Assessment → Create Placement Drive → View Analytics → Export CSV/XLSX

| Step | Action | Outcome | Notes |
|---|---|---|---|
| 1 | Login via `/login` UI (`Institute Admin` tab) | **PASS** | Landed on `/institute` (`institute_dashboard.png`) |
| 2 | Create & update student (`POST /institutes/students/create`, `PUT /institutes/students/{id}`) | **PASS** | Department & CGPA persisted |
| 3 | Approve pending resume (`POST /resume/review`) | **PASS** | Verification score recalculated and student notified |
| 4 | Create assessment & 50-question AI gen (`POST /assessments/create`, `generate-from-resume`) | **PASS** | Generated 50 MCQs |
| 5 | Create placement drive (`POST /workflows/placement-drives/create`) | **PASS** | Drive listed for institute students (`500` on live Render until `8de896e` — `BUG-009`) |
| 6 | View analytics & export CSV/XLSX (`GET /institutes/reports/download`) | **PASS** | Both CSV and `.xlsx` streams downloaded cleanly |
| 7 | Multi-tenant boundary check (Inst A vs Inst B) | **FAIL** | `workflows` & `assessments` endpoints lacked institute checks (`BUG-004`, `BUG-005`, `BUG-006`, `BUG-015`) |

---

## Journey 3: Recruiter End-to-End Flow
**Path Tested:** Register Company → Super Admin Approval → Login → Publish Job → AI Rank Applicants → Submit Feedback → Issue Digital Offer → Explore Enterprise UI

| Step | Action | Outcome | Notes |
|---|---|---|---|
| 1 | Register via `/auth/register/recruiter` with one-time code | **PASS** | Company created (`is_verified=False`) |
| 2 | Super Admin approves company code (`POST /admin/company-codes/{id}/approve`) | **PASS** | Recruiter account activated |
| 3 | Login via `/login` UI → `/recruiter` | **PASS** | Dashboard rendered live job/applicant counts (`recruiter_dashboard.png`) |
| 4 | Create job (`POST /companies/jobs`) & AI rank (`POST /companies/jobs/{id}/ai-rank`) | **PASS** | Ranked applied candidate (`55.5%` match) |
| 5 | Submit feedback & issue digital offer (`POST /companies/interviews/feedback`, `POST /offers/issue`) | **PASS** | Offer persisted (`15.0 LPA`), cross-company IDOR failed (`BUG-007`, `BUG-008`) |
| 6 | Candidate Compare (`/recruiter/candidates/compare`) | **FAIL** | `403` in UI + `500` in API (`BUG-011`) |

---

## Journey 4: Super Admin End-to-End Flow
**Path Tested:** Login → Create Institute → Generate & Approve Company Codes → Global Search → Fraud Scan → Platform & Learning Analytics → Audit Logs

| Step | Action | Outcome | Notes |
|---|---|---|---|
| 1 | Login via `/login` UI → `/admin` | **PASS** | Rendered 2 institutes, 3 students (`admin_dashboard.png`, table clipped at `1366x768`) |
| 2 | Create second institute (`Beta Engineering College`) | **PASS** | Created & isolated for multi-tenant tests |
| 3 | Generate & approve company registration codes | **PASS** | Activated Alpha Tech & Omega Systems |
| 4 | Masked cross-institute student search (`GET /admin/students/search`) | **PASS** | PII masked cleanly for external institutes |
| 5 | Trigger Fraud Scan (`POST /admin/fraud-detection/scan/1`) & View Analytics | **PASS** | `200 OK` (would crash on students with projects — `BUG-031`) |
| 6 | Review Audit Logs (`GET /admin/logs`, `/admin/audit-logs/system`, `/export`) | **PASS (partial)** | `AuditLog` & CSV export worked; `SystemAuditLog` empty (`0` rows — `BUG-028`) |

---

## Journey 5: Cross-Module Integration Flow
**Path Tested:** Student uploads resume → Institute approves resume → Assessment submitted → Verification Score updates → Job application submitted → AI Rank evaluates candidate → Recruiter issues Digital Offer → Student accepts Offer (`automation_engine.on_offer_accepted`) → Recruiter dashboard reflects `offer` stage

- **Outcome:** **PASS** (API integration verified end-to-end across SQLAlchemy models and dashboards; visible live in `recruiter_dashboard.png` showing `Albert Einstein` at stage `offer`, match `55.5%`).
- **Caveat:** Viewing that application in the Student UI `/student/jobs` crashed due to `BUG-010`, and `AutomationEngine` hooks for assessments/jobs (`on_assessment_completed`, `on_job_posted`) remain unwired and crash when called (`BUG-029`).
