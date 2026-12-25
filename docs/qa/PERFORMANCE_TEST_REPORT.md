# TalentMatrix AI — Performance Test Report (Phase 16)

**Measurement Method:** Actual wall-clock HTTPX timings across `101` local API requests + Playwright Navigation Timing (`domCompleteMs`, `ttfbMs`, `loadMs`) across `43` browser page visits on Next.js dev server + observed Render cold-start timing. No synthetic/invented Lighthouse scores are claimed.

---

## 1. Local Isolated Backend API Latency (`101` HTTP Requests)

- **Minimum:** `2.1 ms` (`OPTIONS /auth/login`)
- **Median:** `16.7 ms`
- **Maximum:** `454.3 ms`

### Slowest Observed API Calls (Expected Bcrypt Work Factor)
| Method | Endpoint | Status | Duration (ms) | Primary Cause |
|---|---|---:|---:|---|
| `POST` | `/api/v1/auth/register/recruiter` | `200` | `454.3` | Synchronous `bcrypt` password hashing |
| `POST` | `/api/v1/auth/login` | `400` | `451.4` | Synchronous `bcrypt` password verification |
| `POST` | `/api/v1/auth/login` | `200` | `445.4` | Synchronous `bcrypt` password verification + session write |
| `POST` | `/api/v1/auth/register/student` | `200` | `372.7` | Synchronous `bcrypt` password hashing |

### Representative Feature Endpoint Timings
- `GET /api/v1/students/profile`: `~10–29 ms`
- `POST /api/v1/resume/upload` (MockAI): `32.4–45.1 ms`
- `GET /api/v1/verification`: fast (`<50 ms`)
- `GET /api/v1/analytics/platform` / `/analytics/institute/skills` / `/admin/logs`: `<50 ms` on small dataset

---

## 2. Frontend Page Load Timings (Playwright on Local Next.js 16 Turbopack Dev Server)

*(Note: Local `next dev` includes first-visit Turbopack route compilation overhead, explaining multi-second TTFB on cold routes.)*

- **Total Load Duration (`loadMs`, 43 visits):** Min `1,950 ms` | Median `2,923 ms` | Max `10,716 ms`
- **`domCompleteMs`:** Min `307 ms` | Median `1,232 ms` | Max `8,942 ms`
- **Slowest Dev-Server Cold Compiles Observed:**
  - `/student/gamification`: `ttfbMs=8145`, `domCompleteMs=8579`, `loadMs=10716`
  - `/student/profile`: `ttfbMs=8597`, `domCompleteMs=8942`, `loadMs=10562`
  - `/recruiter/jobs/2`: `ttfbMs=8398`, `domCompleteMs=8799`, `loadMs=10460`

---

## 3. Deployed Render & AI Performance Observations

1. **Render Free-Tier Cold Start:**
   - First `GET https://talentmatrix-qm1r.onrender.com/` after sleep exceeded `30s` (`httpx.ReadTimeout` at `37s` script runtime) and succeeded with `200 OK` on retry (`65s` timeout). Warm subsequent API calls completed within `13s` across `16` sequential HTTP calls.
2. **Gemini API Retry Fan-Out Hang (`BUG-023`):**
   - When `GEMINI_API_KEY` was active against an unreachable/proxied network, `POST /resume/upload` timed out after `>30s` because `GeminiProvider` + `AIRouter` executes up to `24` sequential blocking SDK calls without a per-request timeout.
3. **Database N+1 & Unpaginated Query Patterns Identified (Code Audit):**
   - `workflows.py`: `get_pending_student_profiles`, `get_pending_resumes`, `get_placement_drives` execute per-row `db.query(...)` inside Python loops (`N+1`).
   - `admin.py` (`get_all_institutes`), `analytics.py` (`branch_wise_analytics`), `company.py` (`browse_public_jobs`): issue per-item queries in loops and lack `limit`/`offset` pagination parameters on several list endpoints.
4. **Lighthouse Audit (`TC-UI-012`):** `BLOCKED` — Lighthouse CLI unavailable / local network blocks Google Fonts & external checks.
