# TalentMatrix Docker Deployment Assets

This directory outlines the containerized build configs for the TalentMatrix monorepo.

* The production Dockerfiles are defined directly within each project folder:
  * [backend/Dockerfile](file:///d:/Project/Model/AI%20Model/backend/Dockerfile)
  * [frontend/Dockerfile](file:///d:/Project/Model/AI%20Model/frontend/Dockerfile)
* The multi-service local environment orchestrator is configured at the monorepo root:
  * [docker-compose.yml](file:///d:/Project/Model/AI%20Model/docker-compose.yml)

## Service Infrastructure Map
1. **Frontend**: Next.js 16 Web Client running on Port `3000`.
2. **Backend**: FastAPI API endpoint running on Port `8000`.
3. **Database**: PostgreSQL database mapping to standard Port `5432`.
4. **Cache**: Redis session key-value store mapping to Port `6379`.
