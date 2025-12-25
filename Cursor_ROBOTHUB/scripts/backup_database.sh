#!/bin/bash
# Backup PostgreSQL Database
# Usage: ./backup_database.sh [backup_name]

set -e

# Configuration
DB_HOST="${POSTGRES_HOST:-localhost}"
DB_PORT="${POSTGRES_PORT:-5432}"
DB_NAME="${POSTGRES_DB:-trading_platform}"
DB_USER="${POSTGRES_USER:-trading_user}"
BACKUP_DIR="${BACKUP_DIR:-./backups}"
DATE=$(date +%Y%m%d_%H%M%S)
BACKUP_NAME="${1:-backup_${DATE}}"
RETENTION_DAYS="${RETENTION_DAYS:-30}"

# Create backup directory if it doesn't exist
mkdir -p "$BACKUP_DIR"

# Full backup
echo "Starting database backup: $BACKUP_NAME"
PGPASSWORD="${POSTGRES_PASSWORD}" pg_dump -h "$DB_HOST" -p "$DB_PORT" -U "$DB_USER" -d "$DB_NAME" \
    -F c -f "$BACKUP_DIR/${BACKUP_NAME}.dump"

# Compress backup
gzip "$BACKUP_DIR/${BACKUP_NAME}.dump"
echo "Backup completed: $BACKUP_DIR/${BACKUP_NAME}.dump.gz"

# Remove old backups (older than RETENTION_DAYS)
find "$BACKUP_DIR" -name "*.dump.gz" -mtime +$RETENTION_DAYS -delete
echo "Cleaned up backups older than $RETENTION_DAYS days"

# Upload to S3/GCS if configured
if [ ! -z "$S3_BUCKET" ]; then
    echo "Uploading to S3: $S3_BUCKET"
    aws s3 cp "$BACKUP_DIR/${BACKUP_NAME}.dump.gz" "s3://$S3_BUCKET/database-backups/${BACKUP_NAME}.dump.gz"
fi

echo "Backup process completed successfully"

