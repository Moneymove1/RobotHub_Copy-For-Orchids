#!/bin/bash
# Backup Redis Database
# Usage: ./backup_redis.sh

set -e

REDIS_HOST="${REDIS_HOST:-localhost}"
REDIS_PORT="${REDIS_PORT:-6379}"
REDIS_PASSWORD="${REDIS_PASSWORD:-}"
BACKUP_DIR="${BACKUP_DIR:-./backups/redis}"
DATE=$(date +%Y%m%d_%H%M%S)
BACKUP_NAME="redis_backup_${DATE}.rdb"
RETENTION_DAYS="${RETENTION_DAYS:-30}"

# Create backup directory
mkdir -p "$BACKUP_DIR"

# Build Redis CLI command
REDIS_CMD="redis-cli -h $REDIS_HOST -p $REDIS_PORT"
if [ ! -z "$REDIS_PASSWORD" ]; then
    REDIS_CMD="$REDIS_CMD -a $REDIS_PASSWORD"
fi

# Trigger BGSAVE
echo "Triggering Redis BGSAVE..."
$REDIS_CMD BGSAVE

# Wait for BGSAVE to complete
while [ "$($REDIS_CMD LASTSAVE)" -eq "$($REDIS_CMD LASTSAVE)" ]; do
    sleep 1
done

# Get Redis data directory (default location)
REDIS_DATA_DIR="${REDIS_DATA_DIR:-/var/lib/redis}"

# Copy RDB file to backup directory
if [ -f "$REDIS_DATA_DIR/dump.rdb" ]; then
    cp "$REDIS_DATA_DIR/dump.rdb" "$BACKUP_DIR/$BACKUP_NAME"
    echo "Redis backup completed: $BACKUP_DIR/$BACKUP_NAME"
else
    echo "Warning: Redis dump file not found at $REDIS_DATA_DIR/dump.rdb"
fi

# Compress backup
gzip "$BACKUP_DIR/$BACKUP_NAME"
echo "Compressed backup: $BACKUP_DIR/${BACKUP_NAME}.gz"

# Remove old backups
find "$BACKUP_DIR" -name "*.rdb.gz" -mtime +$RETENTION_DAYS -delete
echo "Cleaned up backups older than $RETENTION_DAYS days"

# Upload to S3 if configured
if [ ! -z "$S3_BUCKET" ]; then
    echo "Uploading to S3: $S3_BUCKET"
    aws s3 cp "$BACKUP_DIR/${BACKUP_NAME}.gz" "s3://$S3_BUCKET/redis-backups/${BACKUP_NAME}.gz"
fi

echo "Redis backup process completed successfully"

