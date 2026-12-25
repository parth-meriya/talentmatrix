# TalentMatrix AI — Render & Vercel Deployment Report (Phase 17)

**Audit Date:** 2026-12-13  
**Deployed Frontend:** `https://talentmatrix.vercel.app` (Vercel / Next.js)  
**Deployed Backend:** `https://talentmatrix-qm1r.onrender.com` (Render Web Service)

---

## 1. Vercel Frontend Verification

| Check | Result | Evidence |
|---|---|---|
| Homepage `/` availability | **PASS** | `HTTP 200`, redirects cleanly to `/login` |
| `/login` page rendering & responsive check | **PASS** | `HTTP 200`, `0` console errors, `0` failed requests (`1366x768` & `390x844`) |
| Direct protected URL navigation (`/student`, `/institute`, `/recruiter`, `/admin`) | **PASS** | All returned `HTTP 200` and redirected to `/login` |
| Configured API Base URL (`NEXT_PUBLIC_API_URL`) | **PASS** | Compiled bundle chunk `2b9_yiad8f-sa.js` contains `https://talentmatrix-qm1r.onrender.com/api/v1` |
| Zero `localhost` references in production bundle | **FAIL (`BUG-032`)** | Chunk `2b9_yiad8f-sa.js` still contains `'http://localhost'` (from hardcoded `localhost:8000` iCal link in `/recruiter/calendar`) |
| Latest local commits deployed to Vercel (`494373d`, `ac6fb74`, `8de896e`) | **BLOCKED** | `git push origin main` blocked on current network by `schannel: SEC_E_UNTRUSTED_ROOT (0x80090325)` |
| Local `npm run build` verification | **BLOCKED** | Fails offline because `next/font/google` cannot fetch `Geist` / `Geist Mono` from `fonts.googleapis.com` |

---

## 2. Render Backend Verification

| Check | Result | Evidence |
|---|---|---|
| Service availability & health check (`GET /`) | **PASS** | `HTTP 200` `{"status":"healthy","service":"TalentMatrix AI","api_docs_path":"/api/v1/docs"}` |
| Cold-start wake behavior | **OBSERVED** | Initial request after idle timed out at `30s` (`37s` total); subsequent `65s` request succeeded and warmed service |
| Authentication & Profile endpoints (`/auth/login`, `/profile`) | **PASS** | `HTTP 200` for Super Admin, Institute Admin, and Student (`EN101`) |
| Student, Assessment, Institute Roster, Super Admin APIs | **PASS** | `/students/profile`, `/recommendations`, `/scores`, `/assessments/list`, `/institutes/students`, `/admin/institutes`, `/admin/logs` all returned `HTTP 200` |
| Institute Analytics & Placement Drives (`GET /analytics/institute`, `GET /workflows/placement-drives`) | **FAIL (`BUG-009`)** | Both return `HTTP 500 Internal Server Error` on live Render until local fix `8de896e` is pushed & deployed |
| Persistent Database / Neon Alignment | **FAIL (`BUG-034`)** | Render `/admin/institutes` showed freshly seeded `2026-12-13` record (`user_id=3`) instead of pre-existing Neon data — verify `DATABASE_URL` in Render Environment |
| Security Headers & CORS on Render | **FAIL (`BUG-024`, `BUG-025`)** | `CORS` returns `Access-Control-Allow-Origin: *`; `Strict-Transport-Security` header missing |
| Container restart & persistent file storage test | **BLOCKED** | No Render dashboard/API credentials available to force restart |

---

## 3. Repository Deployment Hygiene

- **Git Sync Status:** Local `main` is **3 commits ahead** of `origin/main` (`494373d`, `ac6fb74`, `8de896e`), plus new QA documentation & test artifacts created in this audit.
- **Unmounted / Stale Artifacts:** `railway.json` and `Dockerfile` exist at root alongside `backend/Dockerfile` (`render.yaml` was previously removed).
