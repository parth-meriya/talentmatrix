# Stage 1: Dependency builder
FROM python:3.12-slim AS builder
WORKDIR /build

RUN apt-get update && apt-get install -y --no-install-recommends \
    build-essential \
    libpq-dev \
    && rm -rf /var/lib/apt/lists/*

COPY . .
RUN if [ -f requirements.txt ]; then \
        pip install --no-cache-dir --user -r requirements.txt; \
    elif [ -f backend/requirements.txt ]; then \
        pip install --no-cache-dir --user -r backend/requirements.txt; \
    fi

# Stage 2: Production runtime environment
FROM python:3.12-slim

RUN apt-get update && apt-get install -y --no-install-recommends \
    libpq5 \
    && rm -rf /var/lib/apt/lists/*

COPY --from=builder /root/.local /root/.local
ENV PATH=/root/.local/bin:$PATH

# Copy files into /app
COPY . /app

# Guarantee /app contains app/ directory regardless of Railway build context
RUN if [ -d /app/backend/app ]; then \
        cp -r /app/backend/* /app/ && rm -rf /app/backend; \
    fi

WORKDIR /app
ENV PYTHONPATH=/app

EXPOSE 8000
CMD ["python", "-c", "import os, uvicorn; raw=os.getenv('PORT','8000'); port=int(raw) if raw.isdigit() else 8000; uvicorn.run('app.main:app', host='0.0.0.0', port=port)"]
