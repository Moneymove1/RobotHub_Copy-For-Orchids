# Disaster Recovery Plan - RobotTraderHub

## Overview

This document outlines the disaster recovery procedures for RobotTraderHub platform.

## Recovery Objectives

- **RTO (Recovery Time Objective)**: 1 hour
- **RPO (Recovery Point Objective)**: 6 hours

## Backup Strategy

### Database Backups

1. **Full Backup**: Daily at 02:00 UTC
2. **Incremental Backup**: Every 6 hours
3. **Retention**: 30 days
4. **Storage**: Local + Cloud (S3/GCS)

**Manual Backup**:
```bash
./scripts/backup_database.sh [backup_name]
```

**Restore Database**:
```bash
./scripts/restore_database.sh backups/backup_YYYYMMDD_HHMMSS.dump.gz
```

### Redis Backups

1. **Backup**: Daily at 03:00 UTC
2. **Retention**: 30 days
3. **Storage**: Local + Cloud (S3/GCS)

**Manual Backup**:
```bash
./scripts/backup_redis.sh
```

## Recovery Procedures

### Scenario 1: Database Corruption/Loss

1. **Identify the issue**
   - Check database health: `docker exec postgres pg_isready`
   - Review logs: `docker logs postgres`

2. **Stop affected services**
   ```bash
   docker-compose stop api-gateway auth-service user-service trading-service
   ```

3. **Restore from backup**
   ```bash
   ./scripts/restore_database.sh backups/latest_backup.dump.gz
   ```

4. **Verify data integrity**
   - Check critical tables
   - Verify user count
   - Test authentication

5. **Restart services**
   ```bash
   docker-compose start
   ```

### Scenario 2: Complete Server Failure

1. **Provision new infrastructure**
   - Spin up new servers/containers
   - Configure network and security

2. **Restore from cloud backups**
   ```bash
   # Download from S3
   aws s3 cp s3://bucket/database-backups/latest.dump.gz ./restore.dump.gz
   aws s3 cp s3://bucket/redis-backups/latest.rdb.gz ./restore.rdb.gz
   
   # Restore
   ./scripts/restore_database.sh restore.dump.gz
   # Restore Redis
   gunzip restore.rdb.gz
   redis-cli --rdb restore.rdb
   ```

3. **Update configuration**
   - Environment variables
   - SSL certificates
   - API keys

4. **Start services**
   ```bash
   docker-compose up -d
   ```

5. **Verify functionality**
   - Health checks
   - User login
   - Trading operations

### Scenario 3: Partial Service Failure

1. **Identify failed service**
   ```bash
   docker-compose ps
   docker logs <service_name>
   ```

2. **Restart service**
   ```bash
   docker-compose restart <service_name>
   ```

3. **If restart fails, redeploy**
   ```bash
   docker-compose up -d --force-recreate <service_name>
   ```

## Monitoring and Alerts

- Database replication lag
- Backup completion status
- Disk space usage
- Service health checks

## Testing Schedule

- **Monthly**: Test restore procedures
- **Quarterly**: Full disaster recovery drill
- **Annually**: Review and update plan

## Emergency Contacts

- **Infrastructure Team**: [contact]
- **Database Administrator**: [contact]
- **DevOps Team**: [contact]

## Post-Recovery Checklist

- [ ] Verify all services are running
- [ ] Check data integrity
- [ ] Monitor error rates
- [ ] Review audit logs
- [ ] Update incident report
- [ ] Schedule post-mortem meeting

