#!/bin/bash
echo "🚀 Starting RobotTraderHub Development Environment..."

# Check if .env exists
if [ ! -f backend/.env ]; then
    echo "⚠️  backend/.env not found! Creating from example..."
    cp backend/.env.example backend/.env
    echo "Please update backend/.env with your credentials."
    exit 1
fi

# Build and start services
echo "🐳 Designing container architecture..."
docker-compose up -d --build

echo "waiting for services to stabilize..."
sleep 10

echo "✅ Environment is ready!"
echo "----------------------------------------"
echo "Backend API:      http://localhost:3001"
echo "API Docs:         http://localhost:3001/api/docs"
echo "Guacamole:        http://localhost:8080/guacamole"
echo "Database:         localhost:5432"
echo "Redis:            localhost:6379"
echo "----------------------------------------"
echo "To stop: docker-compose down"
