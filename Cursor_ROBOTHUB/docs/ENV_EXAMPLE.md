# Environment Variables Configuration

Copy this configuration to a `.env` file at the root of the project.

## Required Environment Variables

```env
# =========================
# DATABASE
# =========================
DATABASE_URL=postgresql://robothub:robothub@localhost:5432/robothub

# =========================
# REDIS
# =========================
REDIS_URL=redis://localhost:6379

# =========================
# JWT / AUTH
# =========================
JWT_SECRET=your-super-secret-jwt-key-change-in-production
JWT_ALGORITHM=HS256
JWT_ACCESS_TOKEN_EXPIRE_MINUTES=30
JWT_REFRESH_TOKEN_EXPIRE_DAYS=7

# =========================
# STRIPE (Payment)
# =========================
STRIPE_SECRET_KEY=sk_test_...
STRIPE_PUBLISHABLE_KEY=pk_test_...
STRIPE_WEBHOOK_SECRET=whsec_...

# =========================
# SENDGRID (Email)
# =========================
SENDGRID_API_KEY=SG...
FROM_EMAIL=noreply@robottraderhub.com
FROM_NAME=RobotTraderHub

# =========================
# FRONTEND
# =========================
FRONTEND_URL=http://localhost:3000
VITE_API_URL=http://localhost:8000/api

# =========================
# GUACAMOLE (MT5 Terminal)
# =========================
GUACAMOLE_URL=http://localhost:8080/guacamole

# =========================
# ROBOT CONFIG
# =========================
ROBOT_CONFIG_HMAC_SECRET=your-robot-hmac-secret-key

# =========================
# PASSWORD RESET
# =========================
RESET_TOKEN_EXPIRE_HOURS=24

# =========================
# CORS
# =========================
CORS_ORIGINS=http://localhost:3000,http://localhost:5173
```

## Service Ports

| Service | Port |
|---------|------|
| API Gateway | 8000 |
| Auth Service | 8001 |
| User Service | 8002 |
| Robot Service | 8003 |
| Signal Service | 8004 |
| Billing Service | 8010 |
| Notification Service | 8011 |
| Community Service | 8012 |
| Terminal Service | 8013 |
| Support Service | 8014 |
| Entitlements Service | 8015 |
| Frontend | 3000 |
| PostgreSQL | 5432 |
| Redis | 6379 |

## Getting API Keys

### Stripe
1. Go to https://dashboard.stripe.com
2. Get your test keys from Developers > API keys
3. Set up webhooks in Developers > Webhooks

### SendGrid
1. Go to https://app.sendgrid.com
2. Create an API key in Settings > API Keys
3. Verify your sender domain

### Guacamole (Optional - for MT5 Terminal)
1. Set up Apache Guacamole: https://guacamole.apache.org
2. Configure connection to your MT5 VMs

