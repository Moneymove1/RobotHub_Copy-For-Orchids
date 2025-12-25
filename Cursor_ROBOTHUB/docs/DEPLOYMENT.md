# Deployment Guide - RobotTraderHub

## Prerequisites

- Docker and Docker Compose
- PostgreSQL 15+
- Redis 7+
- Domain name (for production)
- SSL certificates (for production)

## Production Deployment

### 1. Environment Setup

Create `.env.production` file:

```bash
# Database
DATABASE_URL=postgresql+asyncpg://user:pass@postgres:5432/trading_platform
POSTGRES_DB=trading_platform
POSTGRES_USER=trading_user
POSTGRES_PASSWORD=<secure-password>

# Redis
REDIS_URL=redis://redis:6379
REDIS_PASSWORD=<secure-password>

# JWT
JWT_SECRET=<generate-secure-random-string>
JWT_ALGORITHM=HS256

# Encryption
ENCRYPTION_KEY=<generate-using: python -c "from cryptography.fernet import Fernet; print(Fernet.generate_key().decode())">

# Stripe
STRIPE_SECRET_KEY=sk_live_...
STRIPE_PUBLISHABLE_KEY=pk_live_...
STRIPE_WEBHOOK_SECRET=whsec_...

# SendGrid
SENDGRID_API_KEY=SG....
EMAIL_FROM=noreply@yourdomain.com

# CORS
ALLOWED_ORIGINS=https://yourdomain.com,https://www.yourdomain.com

# Environment
ENVIRONMENT=production
DEBUG=false
```

### 2. Build Docker Images

```bash
docker-compose -f docker/docker-compose.production.yml build
```

### 3. Initialize Database

```bash
# Start PostgreSQL
docker-compose -f docker/docker-compose.production.yml up -d postgres

# Run migrations
docker exec -i trading-postgres-prod psql -U trading_user -d trading_platform < database/migrations/001_initial_schema.sql
```

### 4. Start Services

```bash
docker-compose -f docker/docker-compose.production.yml up -d
```

### 5. Verify Deployment

```bash
# Check all services are running
docker-compose -f docker/docker-compose.production.yml ps

# Check logs
docker-compose -f docker/docker-compose.production.yml logs -f

# Test health endpoints
curl http://localhost:3000/health
```

## Nginx Configuration

For production, configure Nginx as reverse proxy:

```nginx
server {
    listen 80;
    server_name yourdomain.com;
    return 301 https://$server_name$request_uri;
}

server {
    listen 443 ssl http2;
    server_name yourdomain.com;

    ssl_certificate /path/to/cert.pem;
    ssl_certificate_key /path/to/key.pem;

    location / {
        proxy_pass http://localhost:3000;
        proxy_set_header Host $host;
        proxy_set_header X-Real-IP $remote_addr;
        proxy_set_header X-Forwarded-For $proxy_add_x_forwarded_for;
        proxy_set_header X-Forwarded-Proto $scheme;
    }
}
```

## Monitoring

### Health Checks

All services expose `/health` endpoints:
- API Gateway: `http://localhost:3000/health`
- Auth Service: `http://localhost:3001/health`
- Other services: Similar pattern

### Logs

View logs:
```bash
docker-compose -f docker/docker-compose.production.yml logs -f [service-name]
```

## Backup

### Database Backup

```bash
# Create backup
docker exec trading-postgres-prod pg_dump -U trading_user trading_platform > backup.sql

# Restore backup
docker exec -i trading-postgres-prod psql -U trading_user trading_platform < backup.sql
```

### Automated Backups

Set up cron job:
```bash
0 2 * * * docker exec trading-postgres-prod pg_dump -U trading_user trading_platform > /backups/backup-$(date +\%Y\%m\%d).sql
```

## Scaling

### Horizontal Scaling

To scale services:
```bash
docker-compose -f docker/docker-compose.production.yml up -d --scale auth-service=3
```

### Load Balancing

Use Nginx or HAProxy for load balancing between service instances.

## Security Checklist

- [ ] Change all default passwords
- [ ] Use strong JWT secret
- [ ] Enable SSL/TLS
- [ ] Configure firewall
- [ ] Set up rate limiting
- [ ] Enable logging and monitoring
- [ ] Regular security updates
- [ ] Backup strategy in place
- [ ] Disaster recovery plan

