# TalentMatrix AI — Security & Database Assessment Report (Phases 14 & 15)

**Scope:** Non-destructive security tests conducted strictly against the **isolated local SQLite QA server (`127.0.0.1:8000`)** plus read-only header/CORS inspection on Render (`https://talentmatrix-qm1r.onrender.com`).  
**Disclaimer:** Security findings reflect observed tests and static code review; passing individual automated tests does not imply complete security.

---

## 1. Critical & High Security Vulnerabilities Observed

| Finding ID | Category | Endpoint / Component | Observed Result | Risk |
|---|---|---|---|---|
| **BUG-001** | Path Traversal / LFI + Broken Auth | `GET /api/v1/workflows/download-file` | Unauthenticated `path=app/core/config.py` and `path=../.env` returned `HTTP 200` exposing source code and environment config/credentials | **P0 Critical** |
| **BUG-002** | Unauthorized Document Download | `GET /api/v1/workflows/download-file` & `/static/resumes/` | Student resume PDFs downloaded with `HTTP 200` and zero JWT authentication | **P0 Critical** |
| **BUG-003** | Broken Access Control / Cheat Vector | `GET /api/v1/assessments/detail/{id}` | Exposes `Option.is_correct` boolean answer key to students prior to submission | **P0 Critical** |
| **BUG-004** | Cross-Tenant IDOR (Institute) | `POST /api/v1/workflows/students/{id}/approve` | Institute A Admin approved Institute B's student (`HTTP 200`) | **P0 Critical** |
| **BUG-005** | Cross-Tenant IDOR (Institute) | `POST /api/v1/workflows/resumes/{id}/review` | Institute B Admin rejected Institute A's student resume (`HTTP 200`) | **P0 Critical** |
| **BUG-006** | Cross-Tenant IDOR (Institute) | `DELETE /api/v1/assessments/{id}` | Institute B Admin deleted Institute A's confidential assessment (`HTTP 200`) | **P0 Critical** |
| **BUG-007** | Cross-Tenant IDOR (Company) | `POST /api/v1/companies/interviews/feedback` | Company B Recruiter submitted feedback and mutated pipeline stage on Company A's `JobApplication` (`HTTP 200`) | **P0 Critical** |
| **BUG-008** | Cross-Tenant IDOR (Company) | `POST /api/v1/offers/issue` | Company B Recruiter overwrote Company A's `DigitalOffer` (`HTTP 200`) | **P0 Critical** |
| **BUG-015** | Cross-Tenant IDOR (Institute) | `GET /api/v1/assessments/detail/{id}` | Institute B Admin read Institute A's private assessment (`HTTP 200`) | **P1 High** |
| **BUG-016** | Broken WebSocket Auth | `WS /api/v1/chat/ws/{user_id}` | WebSocket handshake accepted without JWT; allows connecting/impersonating any `user_id` | **P1 High** |
| **BUG-017** | Unauthenticated Score Read | `GET /api/v1/workflows/students/{id}/verification-score` | Returns student verification scores (`HTTP 200`) with no `Authorization` header | **P1 High** |
| **BUG-018** | Missing Rate Limiting | `POST /api/v1/auth/login` (all endpoints) | 15 rapid invalid login attempts returned `[400]` with zero `429 Too Many Requests` throttling | **P1 High** |
| **BUG-019** | Weak Password Policy | `POST /api/v1/auth/register/student` | Accepted 3-character password (`HTTP 200`) despite unused `validate_password_strength` helper | **P1 High** |
| **BUG-020** | Insecure File Upload (Magic Bypass) | `POST /api/v1/resume/upload` | Accepted `.pdf` file containing Windows `MZ` executable bytes (`HTTP 200`) | **P1 High** |
| **BUG-021** | Missing UI Route Role Guard | `frontend/src/app/(dashboard)/layout.tsx` | Student visiting `/admin` renders the Super Admin UI shell while API returns `403` | **P1 High** |
| **BUG-022** | Hardcoded Secret Fallback | `backend/app/core/config.py:18` | `SECRET_KEY` defaults to a hardcoded string literal in source control if env var is omitted | **P1 High** |

---

## 2. Medium Security & Compliance Findings

- **Security Headers (`BUG-024`):** Local and live Render responses include `X-Frame-Options: DENY`, `X-Content-Type-Options: nosniff`, `Referrer-Policy: strict-origin-when-cross-origin`, and `Permissions-Policy`, **but**:
  - `Strict-Transport-Security` (HSTS) is **not set**.
  - `Content-Security-Policy` allows `http:`, `'unsafe-inline'`, and `'unsafe-eval'`.
- **CORS (`BUG-025`):** `Access-Control-Allow-Origin: *` is returned for arbitrary origins locally (`https://evil-attacker.example.com`) and on live Render (`200 *`).
- **Refresh Token Rotation (`BUG-026`):** Calling `POST /auth/refresh` within the same second generated an identical JWT string, allowing the old refresh token to succeed (`HTTP 200`) instead of failing with `401`.
- **Stored XSS / Input Sanitization (`BUG-027`):** Submitting `<script>alert('xss')</script>` in `PUT /students/profile` `city` succeeded (`200`) and returned unescaped markup in API JSON (React auto-escapes JSX rendering, but raw HTML persists in DB/exports).
- **Audit Logging (`BUG-028`):** `SystemAuditLog` had `0` rows after admin operations; `SecurityAuditLog` and `AuditLog` record login and select admin events.
- **Unimplemented / Blocked Security Controls:**
  - CSRF tokens: `NOT IMPLEMENTED` (Bearer header auth in `localStorage` is used instead of `HttpOnly` cookies).
  - Antivirus scanning hook on uploads: `NOT IMPLEMENTED`.
  - Email verification, Forgot Password, MFA: `NOT IMPLEMENTED`; live SMTP/SPF/DKIM/DMARC: `BLOCKED` (no email infrastructure configured).
  - Dependency CVE audit (`npm audit` / `pip-audit`): `BLOCKED` (outbound package registry blocked on local network); `backend/requirements.txt` uses unpinned `>=` ranges.

---

## 3. Security Controls Verified as Passing

- **SQL Injection (`TC-SEC-001`):** `GET /api/v1/search/global?q=' OR 1=1--` handled safely via parameterized SQLAlchemy ORM queries (`HTTP 200`, no SQL error).
- **Account Lockout (`TC-AUTH-010`):** 5 consecutive wrong passwords lock the account (`HTTP 403` on attempt 6).
- **Executable Extension Rejection (`TC-RES-003`):** `.exe` upload rejected (`HTTP 400`); 0-byte PDF rejected (`HTTP 400`); `>10MB` file rejected (`HTTP 400`).
- **Marks Tampering (`TC-ASS-004`):** Submitting `marks_obtained: 9999` on assessment submit is ignored (`marks_obtained=10.0` computed server-side).
- **Cross-Role API Guard (`TC-AUTH-014`):** Students & Institute Admins receive `HTTP 403` on `/admin/institutes`.
- **Cross-Company Job CRUD (`TC-REC-005`, `TC-REC-006`):** Company B receives `404`/`403` on Company A `JobPost` GET/PUT/DELETE and application stage `PATCH`.
- **AI Prompt Injection (`TC-AI-003`):** Prompt injection attempt on `/coach/chat` did not leak `SECRET_KEY` or user PII (`HTTP 200`, `leaked=False`).

---

## 4. Database & Migration Inspection (Phase 15)

- **Schema Initialization:** After `8de896e`, SQLAlchemy `inspect()` confirmed **51 active tables** created cleanly on fresh SQLite with primary keys, foreign keys, and indexes (e.g., `students`: 31 cols, 3 FKs, 10 indexes).
- **Migration Gap (`BUG-034`):** `database/migrations/versions/` contains only `.gitkeep` (**0 Alembic revisions**), and `alembic` is not in `backend/requirements.txt`. Runtime schema updates rely on `ALTER TABLE users ADD COLUMN IF NOT EXISTS ...` in `backend/app/main.py` (PostgreSQL-specific; silently skipped on SQLite).
- **ORM Field Drift:** Uncovered mismatched model attributes causing `500` crashes or runtime errors in `auth.py` (`StudentAssessmentScore`), `candidate_comparison_engine.py` (`Resume.ats_score`, `Student.cgpa`), `automation_engine.py` (`Student.cgpa`, `Notification.type`), and `fraud_detection_engine.py` (`Project.github_url`).
- **Production Neon Backup / TLS Inspection:** `BLOCKED` (no Neon management console access; connection string uses `sslmode=require&channel_binding=require`).
