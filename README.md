# TalentMatrix AI - Placement & Assessment SaaS

TalentMatrix is an enterprise-grade, multi-tenant SaaS application that automates resume evaluation, skill gap diagnostics, dynamic assessments, and career placement recommendations.

---

## 🏗️ Architecture Design & Data Flow

```
                  +-----------------------------------------+
                  |         Next.js 16 Web Client           |
                  +--------------------|--------------------+
                                       |
                                    REST APIs
                                       v
                  +-----------------------------------------+
                  |      FastAPI Backend (OAuth2 + JWT)     |
                  +---------|-------------------|-----------+
                            |                   |
                            v                   v
                  +------------------+  +-------------------+
                  | PostgreSQL Neon  |  |    Redis Cache    |
                  +------------------+  +-------------------+
```

---

## ⚙️ Tech Stack & Monorepo Layout

* **Frontend**: Next.js 16 (App Router), React, TypeScript, Tailwind CSS, shadcn/ui, TanStack Query, Axios (Token Auto-Refresh Interceptors).
* **Backend**: FastAPI, Python 3.12+, SQLAlchemy 2, Alembic, Pydantic v2.
* **Database & Caching**: PostgreSQL, Redis Cache.
* **Storage**: Supabase Storage / Cloudinary.
* **Containerization**: Docker & Docker Compose.

---

## 📂 Repository File Index

```
talentmatrix/
├── .github/workflows/   # CI/CD action automation pipelines
├── backend/             # FastAPI backend engine & tests
├── frontend/            # Next.js web application
├── database/            # Alembic DB migrations
├── docs/                # Architecture and API documentation guides
├── docker-compose.yml   # Multi-service local orchestrator
└── README.md            # Installation & setup manuals
```

---

## 🚀 Native Local Quickstart

### 1. Backend API Server Setup
1. Navigate to backend:
   ```bash
   cd backend
   ```
2. Initialize and activate virtual environment:
   ```bash
   python -m venv venv
   .\venv\Scripts\activate   # On Windows
   source venv/bin/activate  # On Linux/macOS
   ```
3. Install package dependencies:
   ```bash
   pip install -r requirements.txt
   ```
4. Copy env configs:
   ```bash
   cp ../.env.example .env
   ```
5. Seed database:
   ```bash
   python -c "from scratch.seed_db import seed; seed()"
   ```
6. Start uvicorn server:
   ```bash
   uvicorn app.main:app --reload --port 8000
   ```

### 2. Frontend Web Server Setup
1. Navigate to frontend:
   ```bash
   cd frontend
   ```
2. Install npm packages:
   ```bash
   npm install
   ```
3. Boot Next.js dev server:
   ```bash
   npm run dev
   ```
4. Access web view at `http://localhost:3000`.

---

## 🐳 1-Command Docker Setup

Ensure Docker Desktop is running, then launch the entire stack:

```bash
docker compose up --build
```
*Starts PostgreSQL, Redis cache, backend API endpoints, and Next.js client connected automatically.*

---

## 🧪 Running Quality Tests

Verify the backend test coverage:
```bash
cd backend
pytest --cov=app tests/
```
