FROM python:3.11-slim

WORKDIR /app

ENV PYTHONUNBUFFERED=1 \
    PYTHONDONTWRITEBYTECODE=1 \
    STORAGE_URL=/app/data \
    PORT=8080

# Install uv for fast, reliable package management
COPY --from=ghcr.io/astral-sh/uv:latest /uv /uvx /bin/

# Copy dependency specifications and lockfile
COPY pyproject.toml uv.lock ./

# Install dependencies into system environment using uv
RUN uv pip install --system --no-cache -r pyproject.toml

# Copy application and templates
COPY app/ ./app/
COPY internal/web/templates/ ./internal/web/templates/
COPY assets/ ./assets/

# Data directory for persistent storage
RUN mkdir -p /app/data

EXPOSE 8080 10000

CMD ["sh", "-c", "uvicorn app.main:app --host 0.0.0.0 --port ${PORT:-8080}"]