#!/bin/bash
# Development startup script

set -e

echo "Starting RobotTraderHub development environment..."

# Check if Docker is running
if ! docker info > /dev/null 2>&1; then
  echo "Error: Docker is not running. Please start Docker first."
  exit 1
fi

# Start infrastructure services
echo "Starting infrastructure services (PostgreSQL, Redis)..."
docker-compose -f docker/docker-compose.yml up -d postgres redis

# Wait for services to be ready
echo "Waiting for services to be ready..."
sleep 5

# Initialize database
echo "Initializing database..."
./scripts/init_db.sh

echo "Development environment is ready!"
echo ""
echo "Next steps:"
echo "1. Start backend services:"
echo "   cd backend/services/auth-service && python src/main.py"
echo ""
echo "2. Start frontend:"
echo "   cd frontend && npm run dev"
echo ""
echo "3. Access the application:"
echo "   Frontend: http://localhost:3001"
echo "   API Gateway: http://localhost:3000"

