# TalentMatrix AI — Complete Feature Inventory (Phase 1 Discovery)

**Audit Date:** 2026-12-13  
**Scope:** Full-Stack Repository (`backend/`, `frontend/`, `database/`, deployment configs)  
**Planned Coverage:** Foundation through Sprint 5 (Enterprise Modules)

---

## 1. Summary Metrics

| Inventory Category | Count | Notes |
|---|---:|---|
| Frontend Next.js Routes | 36 | 2 public, 9 student, 8 institute, 5 super admin, 11 recruiter, 1 shared chat |
| Reusable Frontend Components | 3 | `GlobalSearchModal`, `WeakSkillClusters`, `ProfileView` |
| Frontend API Client Methods (`src/services/api.ts`) | 104 | Axios instance with refresh interceptor and 502/503/504 retry |
| Backend FastAPI Routers (`app/api/`) | 20 | Mounted at both `/api/v1/*` and root `/*` |
| Backend HTTP / WS Endpoints | 107 + 1 | 107 router endpoints + `GET /` root health endpoint (106 HTTP + 1 WS) |
| Active SQLAlchemy Tables (`app/models/`) | 51 | Registered in `app/models/__init__.py` |
| Unmounted Legacy Models / Routers | 8 / 10 | Leftover Growth Audit / Agency CRM code in `app/routers/` (not mounted) |
| User Roles in Platform | 4 active (+2 RBAC aliases) | `student`, `institute_admin`, `recruiter`, `super_admin` (`recruiter_manager`, `company_hr` aliases in profile) |
| Distinct Implemented Feature Areas | 84 | Across Auth, Student, Resume, Assessment, Coach/Learning, Institute, Recruiter, Super Admin |
| Planned / Stubbed / Not-Implemented Features | 16 | Detailed in Section 6 |

---

## 2. Frontend Route Inventory (`frontend/src/app/`)

### 2.1 Public Routes (2)
| Route | Source File | Component | Purpose |
|---|---|---|---|
| `/` | `frontend/src/app/page.tsx` | `RootPage` | Role-based redirect (`student`, `institute_admin`, `super_admin` → dashboard; omits `recruiter` → `/login`) |
| `/login` | `frontend/src/app/login/page.tsx` | `LoginPage` | 3 tabs: Sign In (Student Portal / Institute Admin), Student Register (`institute_code`), Recruiter Register (`company_registration_code`) |

### 2.2 Student Portal Routes (`/student/*`, 9)
| Route | Source File | Key UI Controls & Features |
|---|---|---|
| `/student` | `src/app/(dashboard)/student/page.tsx` | Academic KPIs, inline Edit Profile modal/form (`full_name`, `current_cgpa`), Skills & Projects display, AI Placement Recommendations |
| `/student/coach` | `src/app/(dashboard)/student/coach/page.tsx` | Readiness score, career summary, skill gaps, RAG chat form (`query`) |
| `/student/roadmap` | `src/app/(dashboard)/student/roadmap/page.tsx` | Personalized roadmaps, modules, lessons, completion toggles, XP tracking |
| `/student/placements` | `src/app/(dashboard)/student/placements/page.tsx` | Campus placement drives list, eligibility indicator, apply modal, offer accept/decline |
| `/student/jobs` | `src/app/(dashboard)/student/jobs/page.tsx` | Public corporate job board, apply modal, My Job Applications status list *(crashes on `.toUpperCase()` when applications exist)* |
| `/student/resume` | `src/app/(dashboard)/student/resume/page.tsx` | PDF/DOCX upload, ATS parsed metrics, version history, delete version, Verification Score breakdown |
| `/student/tests` | `src/app/(dashboard)/student/tests/page.tsx` | Practice test generator, active assessments list, timed MCQ runner, submit & score view |
| `/student/gamification` | `src/app/(dashboard)/student/gamification/page.tsx` | **Orphan route** (not linked in sidebar): XP, level, streak, achievement badges, goals, leaderboard |
| `/student/profile` | `src/app/(dashboard)/student/profile/page.tsx` | Shared `<ProfileView roleFilter="student" />` (6 tabs: Overview, Edit, Statistics, Security, Activity, Notifications) |

### 2.3 Institute Admin Routes (`/institute/*`, 8)
| Route | Source File | Key UI Controls & Features |
|---|---|---|
| `/institute` | `src/app/(dashboard)/institute/page.tsx` | Enrolled count, placement exams, avg CGPA, Student Join Code banner + copy, CGPA distribution bars, `WeakSkillClusters` |
| `/institute/analytics/skills` | `src/app/(dashboard)/institute/analytics/skills/page.tsx` | Department skill heatmap, roadmaps/lessons summary, weak skill clusters |
| `/institute/placements` | `src/app/(dashboard)/institute/placements/page.tsx` | Create/edit/delete placement drive, PDF JD upload, applicant list, stage/offer management |
| `/institute/students/pending` | `src/app/(dashboard)/institute/students/pending/page.tsx` | Pending self-registered student approvals/rejections with rejection reason modal |
| `/institute/resumes` | `src/app/(dashboard)/institute/resumes/page.tsx` | Filter tabs (Pending, Approved, Revision, All), search & branch filter, PDF download/view, Review & Approve/Reject modal |
| `/institute/students` | `src/app/(dashboard)/institute/students/page.tsx` | Search, filter drawer, Create Student modal, CSV Bulk Import, Edit Student modal, CSV & Excel (`.xlsx`) export |
| `/institute/assessments` | `src/app/(dashboard)/institute/assessments/page.tsx` | Manual MCQ builder, Resume-based AI question generator, delete assessment, per-assessment analytics |
| `/institute/profile` | `src/app/(dashboard)/institute/profile/page.tsx` | Shared `<ProfileView roleFilter="institute_admin" />` |

### 2.4 Recruiter Routes (`/recruiter/*`, 11)
| Route | Source File | Key UI Controls & Features |
|---|---|---|
| `/recruiter` | `src/app/(dashboard)/recruiter/page.tsx` | Job KPIs, Hiring Pipeline bar breakdown, Recent Applications table |
| `/recruiter/ai-dashboard` | `src/app/(dashboard)/recruiter/ai-dashboard/page.tsx` | Hiring health score, skill pools, trend & campus cards |
| `/recruiter/assistant` | `src/app/(dashboard)/recruiter/assistant/page.tsx` | AI Recruiter Assistant chat interface |
| `/recruiter/candidates/compare` | `src/app/(dashboard)/recruiter/candidates/compare/page.tsx` | Candidate multi-select + side-by-side comparison *(403 on candidate search + 500 on compare)* |
| `/recruiter/jobs` | `src/app/(dashboard)/recruiter/jobs/page.tsx` | Create/edit/close job posts modal & listings |
| `/recruiter/jobs/[id]` | `src/app/(dashboard)/recruiter/jobs/[id]/page.tsx` | Applicant pipeline list, AI Rank trigger, stage transition modal |
| `/recruiter/documents` | `src/app/(dashboard)/recruiter/documents/page.tsx` | Document metadata table & create modal *(posts synthetic URL string, no multipart file upload)* |
| `/recruiter/talent-pools` | `src/app/(dashboard)/recruiter/talent-pools/page.tsx` | Create & list talent pools |
| `/recruiter/calendar` | `src/app/(dashboard)/recruiter/calendar/page.tsx` | Events list, create modal, `.ics` export link *(hardcoded `localhost:8000`)* |
| `/recruiter/analytics` | `src/app/(dashboard)/recruiter/analytics/page.tsx` | Recruitment conversion funnel & job performance metrics |
| `/recruiter/profile` | `src/app/(dashboard)/recruiter/profile/page.tsx` | Custom company profile editor |

### 2.5 Super Admin & Shared Routes (6)
| Route | Source File | Key UI Controls & Features |
|---|---|---|
| `/admin` | `src/app/(dashboard)/admin/page.tsx` | Campus Tenancies CRUD + logo upload, AI Company Registration Code generator & Approve/Reject, Cross-College Student Search, `WeakSkillClusters` |
| `/admin/analytics/learning` | `src/app/(dashboard)/admin/analytics/learning/page.tsx` | Global learning paths, XP totals, popular skills completion, top institute |
| `/admin/fraud-detection` | `src/app/(dashboard)/admin/fraud-detection/page.tsx` | Fraud risk logs list & Resolve modal |
| `/admin/logs` | `src/app/(dashboard)/admin/logs/page.tsx` | Platform `AuditLog` viewer |
| `/admin/profile` | `src/app/(dashboard)/admin/profile/page.tsx` | Shared `<ProfileView roleFilter="super_admin" />` |
| `/chat` | `src/app/(dashboard)/chat/page.tsx` | Real-time conversation list & messaging across all 4 roles |

---

## 3. Backend API Routers & Endpoints (`backend/app/api/`)

| Router Module | Prefix | Route Count | Key Capabilities |
|---|---|---:|---|
| `auth.py` | `/auth` | 10 | Login, refresh, student/recruiter registration, logout, logout-all, sessions, session revoke, GDPR export, account delete |
| `profile.py` | `/profile` | 7 | Unified profile read/update, avatar/logo upload, password-change block (`403`), account delete, security summary, activity timeline |
| `student.py` | `/students` | 4 | Student profile CRUD, rule-based recommendations, test scores |
| `institute.py` | `/institutes` | 6 | Create student, CSV bulk import, list students, CSV/XLSX download, update student (plus alias) |
| `admin.py` | `/admin` | 12 | Institutes CRUD, `AuditLog` list, AI company code generate/list/approve/reject, duplicate cleanup, masked global search, `SystemAuditLog` list/export |
| `resume.py` | *(root)* | 22 (with aliases) | Resume upload/parse, active/history/delete version, institute pending/all/review/approve/reject |
| `assessment.py` | `/assessments` | 9 | AI resume MCQ gen, student practice gen, create, list, detail, delete, submit/grade, student results, institute analytics |
| `verification.py` | `/verification` | 3 | 5-pillar weighted verification score, history timeline, recalculate |
| `workflows.py` | `/workflows` | 20 | Pending student approve/reject, pending resumes/review, download-file, placement drives CRUD, apply/applicants/status, interviews, offer upload/accept/decline |
| `analytics.py` | `/analytics` | 4 | Institute analytics, platform analytics, institute skills heatmap, admin learning analytics |
| `career_coach.py` | `/coach` | 2 | Career coach diagnostic dashboard, RAG chat (`query`) |
| `learning.py` | `/learning` | 3 | Learning roadmaps list/detail, lesson completion + XP & rule triggers |
| `gamification.py` | `/gamification` | 2 | Gamification XP/badges/goals profile, leaderboard |
| `notifications.py` | `/notifications` | 2 | Notification inbox list & mark-read |
| `company.py` | `/companies` | 15 | Recruiter dashboard, company profile, job CRUD, applicants, AI rank, stage update, analytics, public job browse/apply/my-apps |
| `enterprise_recruiter.py` | `/companies` | 11 | AI hiring dashboard, AI assistant chat, candidate compare, documents, talent pools, interview feedback, calendar events & `.ics` |
| `digital_offer.py` | `/offers` | 3 | Issue digital offer, list student offers, accept/reject (`automation_engine.on_offer_accepted`) |
| `chat.py` | `/chat` | 4 | Conversations, message history, send message, WebSocket `/chat/ws/{user_id}` |
| `fraud.py` | `/admin/fraud-detection` | 3 | Fraud risk logs, scan student, resolve flag |
| `search.py` | `/search` | 1 | Global cross-entity `ilike` search (`Student`, `Company`, `JobPost`, `Assessment`, `Resume`) |

---

## 4. AI & Background Automation Components

1. **AI Router (`backend/app/services/ai_service.py`)**: `AIRouter` routes `gemini -> deepseek -> openai -> claude` with 3 retries, 300s cooldown, and `MockAIProvider` offline fallback. Used by `ResumeAnalysisService`, `AIAssessmentGeneratorService`, `career_coach_service`, `recruitment_ai_service`, and `AIRecruiterAssistantService`.
2. **Verification Engine (`backend/app/services/verification_engine.py`)**: Deterministic weighted scoring (`Resume 25% + Profile 20% + Projects 20% + Skills 15% + Assessments 20%`).
3. **Automation Engine (`backend/app/services/automation_engine.py`)**: Event hooks (`on_assessment_completed`, `on_job_posted`, `on_offer_accepted`, `on_interview_completed`). Only `on_offer_accepted` is invoked from an API route (`digital_offer.py`).
4. **Fraud Detection (`backend/app/services/fraud_detection_engine.py`)**: Checks duplicate resume filenames, duplicate phone numbers, and `Project` URLs.

---

## 5. Planned vs. Implemented Feature Matrix (Foundation – Sprint 5)

| Milestone | Planned Scope | Implementation Status | Gaps / Notes |
|---|---|---|---|
| **Foundation** | Auth, RBAC, DB migrations, Security Headers, Rate Limiting | **PARTIAL** | JWT, lockout, and headers exist; Alembic versions empty (`0` revisions), no rate limiting, no email verification/reset/MFA, wildcard CORS |
| **Sprint 1** | Student Profile, PDF/DOCX Resume Upload, Parsing, Verification Score | **IMPLEMENTED (with bugs)** | Core upload/review/score works; `/resume/analyze` 500s, spoofed PDF magic bytes accepted, `PUT /students/profile` ignores skills |
| **Sprint 2** | Assessments, Question Bank, AI MCQ Gen, Placement Drives, Offers | **IMPLEMENTED (with bugs)** | Manual exams & drives work; `Option.is_correct` leaked to students, `/practice/generate` 500s, cross-tenant IDORs on workflows/assessments |
| **Sprint 3** | AI Career Coach, Learning Roadmaps, Gamification, Skill Analytics | **IMPLEMENTED (with bugs)** | Coach, roadmaps, lesson XP, skill analytics work; `/student/gamification` unlinked in sidebar, Gemini retry hangs without timeout |
| **Sprint 4** | Recruiter Portal, Company Verification, Jobs, ATS Pipeline, AI Ranking | **IMPLEMENTED (with bugs)** | Registration, approvals, jobs, apply, AI rank work; cross-company IDORs on feedback/offers, calendar hardcodes `localhost` |
| **Sprint 5** | Enterprise Suite (Compare, Docs, Talent Pools, Digital Offers, Fraud, Chat, Audit) | **PARTIAL (broken/stubbed)** | Candidate compare 500s + UI 403s, `SystemAuditLog` never populated, `DigitalOffer`/`TalentPoolCandidate` UI missing, WS chat unauthenticated |

---

## 6. Not Implemented / Stubbed Capabilities (16 Tracked Items)

1. Forgot password / self-service password reset endpoints & UI
2. Email verification link workflow (`is_email_verified` defaults `True`)
3. Multi-Factor Authentication (2FA/MFA) enrollment & OTP challenge
4. Rate limiting middleware / Redis throttling (`429 Too Many Requests`)
5. CSRF protection tokens for cookie-based flows
6. Antivirus / malware scanning hook on file uploads
7. Non-MCQ server-side grading (coding, fill-in-the-blank, multiple-correct)
8. Server-side assessment timer & `start_time`/`end_time` enforcement
9. Student placement application withdrawal workflow
10. Multipart file upload for Recruiter Company Documents (currently synthetic string URL)
11. `TalentPoolCandidate` add/remove/list endpoints and UI
12. Enterprise `DigitalOffer` UI (issue modal + student accept/doc upload)
13. `InterviewFeedback` list API & UI viewer
14. Scheduled weekly institute reports & persistent background job retry queue
15. In-app Notification bell UI & mark-read flow
16. Monitoring / Observability integrations (Sentry, OpenTelemetry, Prometheus) & Light/Dark theme toggle
