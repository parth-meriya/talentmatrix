# TalentMatrix Architecture Design Guide

This guide details the decoupled architecture and design patterns behind the TalentMatrix Placement & Assessments SaaS.

---

## 🏗️ Decoupled Monorepo Structure

TalentMatrix operates as a structured monorepo:
* **Frontend**: Next.js 16 App Router using Axios client adapters, TanStack Query states, and Tailwind UI designs.
* **Backend**: FastAPI (Python 3.12+) backend leveraging SQLAlchemy, Pydantic request validators, and JWT auth.
* **Database**: PostgreSQL (Neon for production hosting, SQLite locally).
* **Caching**: Redis (supporting token blacklisting stubs and rate-limit scopes).

---

## 🛠️ Key Design Patterns

### 1. Repository Pattern
* Separates data access queries from business service managers.
* `BaseRepository` provides generic CRUD hooks.
* Derived repositories (e.g. `UserRepository`, `StudentRepository`) handle specific DB logic.

### 2. Dependency Injection (FastAPI)
* Enforces decoupled parameter imports.
* `get_db` yields transactional scopes.
* `get_current_user` and `RoleChecker` inject validated account profiles.

### 3. Axios Interceptor Queuing
* The frontend Axios client intercepts expired tokens (HTTP 401).
* Places concurrent requests in a wait queue, calls `/auth/refresh` to secure a fresh token, and retries the original queries automatically without request drops.
