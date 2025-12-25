# WebSocket Service Dockerfile
FROM python:3.11-slim

WORKDIR /app

# Install system dependencies
RUN apt-get update && apt-get install -y \
    gcc \
    && rm -rf /var/lib/apt/lists/*

# Copy requirements first for caching
COPY backend/services/websocket-service/requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt

# Copy service code
COPY backend/services/websocket-service/src /app/backend/services/websocket-service/src

# Set Python path
ENV PYTHONPATH=/app

# Expose port
EXPOSE 8020

# Health check
HEALTHCHECK --interval=30s --timeout=10s --start-period=5s --retries=3 \
    CMD python -c "import urllib.request; urllib.request.urlopen('http://localhost:8020/health')" || exit 1

# Run the service
CMD ["python", "-m", "uvicorn", "backend.services.websocket-service.src.main:app", "--host", "0.0.0.0", "--port", "8020"]

