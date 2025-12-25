# Entitlements Service Dockerfile
FROM python:3.11-slim

WORKDIR /app

# Install system dependencies
RUN apt-get update && apt-get install -y \
    gcc \
    libpq-dev \
    && rm -rf /var/lib/apt/lists/*

# Copy requirements first for caching
COPY backend/services/entitlements-service/requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt

# Copy shared modules
COPY backend/shared /app/backend/shared

# Copy service code
COPY backend/services/entitlements-service/src /app/backend/services/entitlements-service/src

# Set Python path
ENV PYTHONPATH=/app

# Expose port
EXPOSE 8015

# Health check
HEALTHCHECK --interval=30s --timeout=10s --start-period=5s --retries=3 \
    CMD python -c "import urllib.request; urllib.request.urlopen('http://localhost:8015/health')" || exit 1

# Run the service
CMD ["python", "-m", "uvicorn", "backend.services.entitlements-service.src.main:app", "--host", "0.0.0.0", "--port", "8015"]

