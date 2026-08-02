# Stage 1: Dependency builder
FROM python:3.12-slim AS builder
WORKDIR /build

RUN apt-get update && apt-get install -y --no-install-recommends \
    build-essential \
    libpq-dev \
    && rm -rf /var/lib/apt/lists/*

# Wildcard copy handles both root context and backend/ context without failing
COPY requirements.txt* ./
COPY backend/requirements.txt* ./
RUN if [ -f requirements.txt ]; then \
        pip install --no-cache-dir --user -r requirements.txt; \
    else \
        pip install --no-cache-dir --user -r backend/requirements.txt; \
    fi

# Stage 2: Production runtime environment
FROM python:3.12-slim
WORKDIR /app/backend

RUN apt-get update && apt-get install -y --no-install-recommends \
    libpq5 \
    && rm -rf /var/lib/apt/lists/*

COPY --from=builder /root/.local /root/.local
ENV PATH=/root/.local/bin:$PATH
ENV PYTHONPATH=/app/backend

COPY . /app/temp
RUN if [ -d /app/temp/backend ]; then \
        cp -r /app/temp/backend/* /app/backend/ && rm -rf /app/temp; \
    else \
        cp -r /app/temp/* /app/backend/ && rm -rf /app/temp; \
    fi

EXPOSE 8000
CMD ["sh", "-c", "exec uvicorn app.main:app --host 0.0.0.0 --port ${PORT:-8000}"]
