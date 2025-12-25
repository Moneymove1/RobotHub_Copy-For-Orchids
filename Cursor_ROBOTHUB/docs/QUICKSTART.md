# RobotTraderHub - Quick Start Guide

## Prerequisites

- Docker & Docker Compose
- Node.js 18+ (for local frontend development)
- Python 3.11+ (for local backend development)
- PostgreSQL 15+ (or use Docker)
- Redis 7+ (or use Docker)

## 🚀 Quick Start with Docker

### 1. Clone and Setup

```bash
# Clone repository
git clone https://github.com/yourusername/robottraderhub.git
cd robottraderhub

# Copy environment file
cp docs/ENV_EXAMPLE.md .env
# Edit .env with your values (Stripe keys, SendGrid, etc.)
```

### 2. Start with Docker Compose

```bash
# Start all services
cd docker
docker-compose -f docker-compose.services.yml up -d

# View logs
docker-compose -f docker-compose.services.yml logs -f

# Stop services
docker-compose -f docker-compose.services.yml down
```

### 3. Access the Application

- **Frontend**: http://localhost:3000
- **API Gateway**: http://localhost:8000
- **API Docs (Swagger)**: http://localhost:8001/docs (auth-service)

---

## 💻 Local Development

### Backend (Python)

```bash
# Create virtual environment
cd backend
python -m venv venv
source venv/bin/activate  # On Windows: venv\Scripts\activate

# Install shared dependencies
pip install -r requirements.txt

# Start individual services
cd services/auth-service
pip install -r requirements.txt
uvicorn src.main:app --reload --port 8001
```

### Frontend (React)

```bash
cd frontend

# Install dependencies
npm install

# Start development server
npm run dev

# Build for production
npm run build
```

---

## 📊 Database Setup

### Run Migrations

```bash
# Connect to PostgreSQL
psql -U robothub -d robothub

# Run migrations in order
\i database/migrations/001_initial.sql
\i database/migrations/002_trading.sql
\i database/migrations/003_entitlements_community.sql
\i database/migrations/004_password_billing.sql
\i database/migrations/005_notifications.sql
```

Or with Docker:

```bash
docker exec -i robothub-postgres psql -U robothub -d robothub < database/migrations/001_initial.sql
```

---

## 🔧 Service Ports

| Service | Port | Description |
|---------|------|-------------|
| Frontend | 3000 | React SPA |
| API Gateway | 8000 | Nginx reverse proxy |
| Auth Service | 8001 | Authentication & JWT |
| User Service | 8002 | User management |
| Robot Service | 8003 | Robot configuration |
| Signal Service | 8004 | Trading signals |
| Billing Service | 8010 | Stripe payments |
| Notification Service | 8011 | Email & push |
| Community Service | 8012 | Community hub |
| Terminal Service | 8013 | MT5 terminal |
| Support Service | 8014 | Tickets & support |
| Entitlements Service | 8015 | Permissions |
| WebSocket Service | 8020 | Real-time updates |
| PostgreSQL | 5432 | Database |
| Redis | 6379 | Cache & pub/sub |

---

## 🧪 Testing

### Backend Tests

```bash
cd backend
pip install -r tests/requirements.txt
pytest tests/ -v
```

### Frontend Tests

```bash
cd frontend

# Unit tests
npm run test

# E2E tests
npm run test:e2e
```

---

## 📦 Build for Production

### Docker Build

```bash
# Build all images
docker-compose -f docker/docker-compose.services.yml build

# Or individual service
docker build -t robothub/auth-service -f docker/services/auth-service/Dockerfile .
```

### Frontend Production Build

```bash
cd frontend
npm run build

# Output in dist/ folder
```

---

## 🔑 Environment Variables

See `docs/ENV_EXAMPLE.md` for all required environment variables.

### Required for Production:

```env
JWT_SECRET=<strong-random-string>
DATABASE_URL=postgresql://user:pass@host:5432/robothub
REDIS_URL=redis://host:6379
STRIPE_SECRET_KEY=sk_live_...
STRIPE_WEBHOOK_SECRET=whsec_...
SENDGRID_API_KEY=SG...
```

---

## 📚 Architecture

```
┌─────────────┐     ┌─────────────┐
│   Frontend  │────▶│ API Gateway │
│   (React)   │     │   (Nginx)   │
└─────────────┘     └──────┬──────┘
                           │
         ┌─────────────────┼─────────────────┐
         ▼                 ▼                 ▼
   ┌──────────┐     ┌──────────┐     ┌──────────┐
   │   Auth   │     │  User    │     │  Robot   │
   │ Service  │     │ Service  │     │ Service  │
   └────┬─────┘     └────┬─────┘     └────┬─────┘
        │                │                │
        └────────────────┼────────────────┘
                         ▼
              ┌─────────────────────┐
              │  PostgreSQL + Redis │
              └─────────────────────┘
```

---

## 🆘 Troubleshooting

### Common Issues

**Port already in use:**
```bash
lsof -i :8001
kill -9 <PID>
```

**Database connection failed:**
```bash
# Check PostgreSQL is running
docker ps | grep postgres

# Check connection
psql -U robothub -h localhost -d robothub
```

**Redis connection failed:**
```bash
redis-cli ping
# Should return: PONG
```

---

## 📞 Support

- Documentation: `/docs`
- Issues: GitHub Issues
- Email: support@robottraderhub.com

