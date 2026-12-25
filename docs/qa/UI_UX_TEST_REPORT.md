# TalentMatrix AI — UI/UX & Responsive Testing Report (Phase 12)

**Tools Executed:**
- Playwright Headless Chromium (`1208`) against `http://localhost:3000` (`43` route visits, `9` viewport overflow checks, `37` screenshots in `docs/qa/evidence/`)
- Antigravity Webview Browser Subagent (`CHROME` / `BROWSER_HOST_FACTS`) against `https://talentmatrix.vercel.app` (`1366x768` and `390x844`)

**Browser Matrix Note:** Chromium passed execution; **Firefox & WebKit (`TC-UI-011`) are `BLOCKED`** (not installed in local environment).

---

## 1. Browser Console, Runtime Page & Network Errors Observed

| Issue | Page / Context | Details & Evidence |
|---|---|---|
| **Runtime Page Crash (`BUG-010`)** | `student` → `/student/jobs` | `pageError`: `Cannot read properties of undefined (reading 'toUpperCase')` at `student/jobs/page.tsx:122` (`docs/qa/evidence/student_jobs.png`). Blank error screen shown to user. |
| **403 API Errors (`BUG-011`)** | `recruiter` → `/recruiter/candidates/compare` | Fires `GET /api/v1/admin/students/search` (`403 Forbidden`), leaving candidate selection empty (`docs/qa/evidence/recruiter_compare.png`). |
| **403 API Errors + Missing Role Guard (`BUG-021`)** | `student` → `/admin` | `DashboardLayout` renders Super Admin UI shell instead of blocking Student (`docs/qa/evidence/student_accessing_admin.png`), firing `GET /api/v1/admin/institutes` (`403`). |
| **Deployed Vercel Errors** | `https://talentmatrix.vercel.app` (`/`, `/login`, protected redirects) | `0` console errors, `0` failed network requests. |

---

## 2. Responsive Layout Results (Horizontal Overflow & Image Integrity)

| Page | `360x800` | `390x844` | `768x1024` | `1366x768` | `1920x1080` | Broken Images |
|---|---|---|---|---|---|---|
| `/login` (Local) | `PASS` (`0px` overflow) | `PASS` (`0px` overflow) | `PASS` (`0px` overflow) | `PASS` (`0px` overflow) | `PASS` (`0px` overflow) | `0` |
| `/login` (Vercel) | *Not tested* | `PASS` | *Not tested* | `PASS` | *Not tested* | `0` |
| `/student` (Local) | `PASS` (`0px` overflow) | `PASS` (`0px` overflow) | `PASS` (`0px` overflow) | `PASS` (`0px` overflow) | `PASS` (`0px` overflow) | `0` |
| All 36 Routes (`1366x768`) | — | — | — | `PASS` (`scrollWidth == 1366`) | — | `0` |

### Component-Level Layout & Visual Defects
1. **Super Admin Table Card Clipping (`BUG-033`):** In `docs/qa/evidence/admin_dashboard.png` (`1366x768`), the `ACTIVE CAMPUS TENANCIES` table exceeds its card width, clipping the right `ACTION` Edit button.
2. **Broken `Ctrl+K` Shortcut (`BUG-036`):** Pressing `Ctrl+K` on `/student` leaves `GlobalSearchModal` closed (`inputCountAfterCtrlK: 0`).
3. **Orphan Route (`BUG-037`):** `/student/gamification` renders properly when visited directly (`student_gamification.png`) but has no sidebar nav item.
4. **Logo & Bar Visual Polish (`BUG-038`):** `/logo.png` displays a visible light square background on the dark `/login` card; `CGPA Distribution Overview` on `/institute` displays a small green stub bar on `0 Students` rows (`institute_dashboard.png`).
5. **Hardcoded Localhost Link (`BUG-032`):** `/recruiter/calendar` renders `<a href="http://localhost:8000/api/v1/companies/calendar/export.ics">`.
6. **Theme Mode (`TC-UI-010`):** Dark mode is forced globally (`bg-slate-950`); light mode toggle is `NOT IMPLEMENTED`.

---

## 3. Evidence Screenshots Stored (`docs/qa/evidence/`)

`37` screenshots captured across all 4 roles, including:
- `login_1366x768.png`
- `student_dashboard.png`, `student_mobile_390x844.png`, `student_jobs.png` *(crash proof)*, `student_accessing_admin.png` *(role-guard gap proof)*, `student_coach.png`, `student_roadmap.png`, `student_placements.png`, `student_resume.png`, `student_tests.png`, `student_gamification.png`, `student_profile.png`
- `institute_dashboard.png`, `institute_resumes.png` *(spoof.pdf proof)*, `institute_students.png`, `institute_assessments.png`, `institute_placements.png`, `institute_skills_analytics.png`, `institute_pending_students.png`, `institute_profile.png`
- `recruiter_dashboard.png`, `recruiter_compare.png` *(403 proof)*, `recruiter_ai_dashboard.png`, `recruiter_assistant.png`, `recruiter_jobs.png`, `recruiter_job_pipeline.png`, `recruiter_documents.png`, `recruiter_talent_pools.png`, `recruiter_calendar.png`, `recruiter_analytics.png`, `recruiter_profile.png`
- `admin_dashboard.png` *(table clipping proof)*, `admin_learning_analytics.png`, `admin_fraud.png`, `admin_logs.png`, `admin_profile.png`
- `chat_student.png`
