# Dockerfile for Analytics Worker
FROM python:3.11-slim

WORKDIR /app

# Install PostgreSQL client library
RUN apt-get update && \
    apt-get install -y --no-install-recommends libpq5 && \
    rm -rf /var/lib/apt/lists/*

# Copy requirements and install
COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt

# Create non-root user for security
RUN useradd -m -u 1000 workeruser && \
    chown -R workeruser:workeruser /app

# Copy worker script
COPY --chown=workeruser:workeruser worker.py .

# Switch to non-root user
USER workeruser

# Run the worker
# The worker will run continuously, processing events from Redis
CMD ["python", "-u", "worker.py"]
