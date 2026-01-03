# Multi-stage Dockerfile for FastAPI Backend
# This optimizes image size and security by separating build and runtime

# ==========================
# Stage 1: Builder
# ==========================
# Install dependencies in a virtual environment
FROM python:3.11-slim as builder

WORKDIR /app

# Install build dependencies
RUN apt-get update && \
    apt-get install -y --no-install-recommends gcc libpq-dev && \
    rm -rf /var/lib/apt/lists/*

# Create virtual environment
RUN python -m venv /opt/venv
ENV PATH="/opt/venv/bin:$PATH"

# Copy and install requirements
COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt

# ==========================
# Stage 2: Runtime
# ==========================
# Minimal runtime image with only necessary files
FROM python:3.11-slim

WORKDIR /app

# Install runtime dependencies (PostgreSQL client library)
RUN apt-get update && \
    apt-get install -y --no-install-recommends libpq5 && \
    rm -rf /var/lib/apt/lists/*

# Copy virtual environment from builder
COPY --from=builder /opt/venv /opt/venv
ENV PATH="/opt/venv/bin:$PATH"

# Create non-root user for security
RUN useradd -m -u 1000 appuser && \
    chown -R appuser:appuser /app

# Copy application code
COPY --chown=appuser:appuser ./app ./app

# Switch to non-root user
USER appuser

# Expose application port
EXPOSE 8000

# Health check - verifies the service is responding
HEALTHCHECK --interval=30s --timeout=10s --start-period=40s --retries=3 \
    CMD python -c "import urllib.request; urllib.request.urlopen('http://localhost:8000/health')" || exit 1

# Run the application with Uvicorn ASGI server
# --host 0.0.0.0: Listen on all network interfaces
# --port 8000: Application port
# --workers 1: Number of worker processes (increase for production)
CMD ["uvicorn", "app.main:app", "--host", "0.0.0.0", "--port", "8000"]
