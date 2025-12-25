# RobotTraderHub

A professional trading platform for selling trading robots, signals, and copy trading services with 24/7 cloud execution.

## Overview

RobotTraderHub is a comprehensive SaaS platform that provides:

- **Trading Robots**: Premium Gold trading robots with cloud execution
- **Trading Signals**: Real-time signals via TradingView integration
- **Copy Trading**: Follow master traders with institutional-grade safeguards
- **Cloud Terminal**: Access MetaTrader 5 directly in your browser
- **Mobile App**: Full-featured iOS and Android applications

## Architecture

```
┌─────────────────────────────────────────────────────────────────┐
│                         CLIENTS                                  │
├─────────────┬─────────────┬─────────────┬─────────────┬─────────┤
│  Web App    │  Mobile App │  Admin Panel │  MT5 EA    │   API   │
│  (React)    │  (RN/Expo)  │   (React)    │  (MQL5)    │  Users  │
└──────┬──────┴──────┬──────┴──────┬──────┴──────┬──────┴────┬────┘
       │             │             │             │           │
       ▼             ▼             ▼             ▼           ▼
┌─────────────────────────────────────────────────────────────────┐
│                    API GATEWAY (FastAPI)                         │
├──────────────────────────────────────────────────────────────────┤
│  Auth  │  Strategy  │  Trading  │  Signals  │  Admin  │  Push   │
│  API   │  Engine    │  API      │  API      │  API    │  API    │
└────────┴─────┬──────┴─────┬─────┴───────────┴─────────┴────┬────┘
               │            │                                │
               ▼            ▼                                ▼
┌──────────────────────┐ ┌──────────────────┐ ┌─────────────────────┐
│   Strategy Engine    │ │   Copy Trading   │ │     FCM Service     │
│   (Server-side IP)   │ │   (5-State SM)   │ │   (Push Notifs)     │
│   - Indicators       │ │   - Slippage     │ │   - iOS/Android     │
│   - Scoring          │ │   - Trade Hash   │ │   - WebPush         │
│   - Filters          │ │   - Latency Mon  │ │                     │
│   - Risk Mgmt        │ │   - Loss Limits  │ │                     │
└──────────┬───────────┘ └────────┬─────────┘ └─────────────────────┘
           │                      │
           ▼                      ▼
┌──────────────────────────────────────────────────────────────────┐
│                        DATA LAYER                                 │
├────────────────────────┬────────────────────┬────────────────────┤
│     PostgreSQL         │       Redis        │     Firebase       │
│     (Primary DB)       │   (Cache/Pub-Sub)  │   (Push/Auth)      │
└────────────────────────┴────────────────────┴────────────────────┘
```

## Key Features

### Strategy Engine (Server-Side IP Protection)
- All trading logic runs server-side to protect intellectual property
- Encrypted strategy weights using Fernet
- A/B testing support for gradual rollouts
- 5-state machine (RUNNING, DEGRADED, PAUSED, HALTED, EMERGENCY)

### Copy Trading with Institutional Safeguards
- SHA-256 trade hashing to prevent duplicate execution
- Slippage control (configurable max slippage)
- Latency monitoring with automatic pause
- Daily and drawdown loss limits

### Cloud MT5 Terminal
- Apache Guacamole integration for browser-based MT5
- No client-side MT5 installation required
- 24/7 execution on dedicated cloud VMs

### Mobile Notifications
- Firebase Cloud Messaging (FCM) for push notifications
- Real-time trade alerts
- Drawdown and system alerts

## Quick Start

### Prerequisites
- Python 3.11+
- Node.js 18+
- PostgreSQL 14+
- Redis 6+
- Docker & Docker Compose (recommended)

### Backend Setup

```bash
# Clone the repository
git clone https://github.com/Moneymove1/RobotHub.git
cd RobotHub

# Create virtual environment
python -m venv venv
source venv/bin/activate  # or `venv\Scripts\activate` on Windows

# Install dependencies
cd backend
pip install -r requirements.txt

# Copy environment file
cp ../.env.example .env
# Edit .env with your configuration

# Run database migrations
alembic upgrade head

# Start the server
uvicorn app.main:app --reload
```

### Frontend Setup

```bash
cd frontend

# Install dependencies
npm install

# Copy environment file
cp .env.example .env.local
# Edit with your configuration

# Start development server
npm run dev
```

### Mobile Setup

```bash
cd mobile

# Install dependencies
npm install

# Start Expo
npx expo start
```

### Docker Setup (Recommended)

```bash
# Start all services
docker-compose up -d

# With Guacamole (for cloud terminal)
docker-compose -f docker-compose.yml -f deploy/docker-compose.guacamole.yml up -d
```

## Project Structure

```
RobotTraderHub/
├── backend/                    # FastAPI Backend
│   ├── app/
│   │   ├── api/v1/            # API endpoints
│   │   ├── core/              # Core utilities
│   │   ├── models/            # SQLAlchemy models
│   │   └── services/          # Business logic
│   │       └── strategy_engine/  # Server-side trading logic
│   └── requirements.txt
├── frontend/                   # React Frontend
│   ├── src/
│   │   ├── components/
│   │   ├── pages/
│   │   ├── hooks/
│   │   └── services/
│   └── package.json
├── mobile/                     # React Native App
│   ├── src/
│   │   ├── screens/
│   │   ├── components/
│   │   └── services/
│   └── package.json
├── mql5/                       # MetaTrader 5 Expert Advisors
│   └── Experts/
│       └── RobotTraderHub/
│           ├── RobotTraderHub_EA.mq5       # Hybrid EA
│           └── RobotTraderHub_Cloud_EA.mq5 # Stateless cloud EA
├── database/                   # SQL Migrations
│   └── migrations/
├── deploy/                     # Deployment configs
│   └── docker-compose.guacamole.yml
└── docs/                       # Documentation
```

## Environment Variables

See [.env.example](.env.example) for all required environment variables.

**Critical Variables:**
- `STRATEGY_ENCRYPTION_KEY`: Encrypts trading strategy weights (IP protection)
- `ROBOT_MASTER_KEY`: Encrypts robot configurations
- `FIREBASE_CREDENTIALS_PATH`: Path to Firebase service account JSON
- `DATABASE_URL`: PostgreSQL connection string
- `REDIS_URL`: Redis connection string

## API Documentation

Once running, access the API documentation at:
- Swagger UI: `http://localhost:8000/docs`
- ReDoc: `http://localhost:8000/redoc`

## Security

- All strategy weights are encrypted using Fernet (AES-256)
- JWT-based authentication with refresh tokens
- 2FA support via TOTP
- Rate limiting on all endpoints
- HMAC signature validation for EA communication
- Audit logging for all admin actions

## Testing

```bash
# Backend tests
cd backend
pytest

# Frontend tests
cd frontend
npm test

# E2E tests
cd frontend
npm run test:e2e
```

## Deployment

### Production Checklist

1. Update all environment variables in `.env`
2. Generate new encryption keys:
   ```bash
   python -c "from cryptography.fernet import Fernet; print(Fernet.generate_key().decode())"
   ```
3. Set up PostgreSQL with replication
4. Configure Redis cluster
5. Set up Nginx reverse proxy
6. Configure SSL certificates
7. Set up monitoring (Prometheus/Grafana)
8. Configure backup jobs

### Docker Production

```bash
docker-compose -f docker-compose.prod.yml up -d
```

## License

Proprietary - All Rights Reserved

## Support

For support, email support@robottraderhub.com

---

Built with ❤️ by the RobotTraderHub Team
