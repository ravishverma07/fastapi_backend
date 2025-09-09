#!/bin/bash

# Production Deployment Script for EasyRent
# This script should be run on the production server

set -e

# Colors for output
RED='\033[0;31m'
GREEN='\033[0;32m'
YELLOW='\033[1;33m'
NC='\033[0m' # No Color

# Configuration
PROJECT_NAME="kiraayepe"
COMPOSE_FILE="docker-compose.prod.yml"
BACKUP_DIR="/backups/kiraayepe"
LOG_DIR="/var/log/kiraayepe"

# Logging function
log() {
    echo -e "${GREEN}[$(date +'%Y-%m-%d %H:%M:%S')] $1${NC}"
}

warn() {
    echo -e "${YELLOW}[$(date +'%Y-%m-%d %H:%M:%S')] WARNING: $1${NC}"
}

error() {
    echo -e "${RED}[$(date +'%Y-%d-%m %H:%M:%S')] ERROR: $1${NC}"
}

# Check if running as root
if [[ $EUID -eq 0 ]]; then
   error "This script should not be run as root"
   exit 1
fi

# Check if docker-compose is available
if ! command -v docker-compose &> /dev/null; then
    error "docker-compose is not installed"
    exit 1
fi

# Check if .env.production exists
if [ ! -f .env.production ]; then
    error ".env.production file not found"
    exit 1
fi

# Create necessary directories
log "Creating necessary directories..."
mkdir -p "$BACKUP_DIR" "$LOG_DIR"

# Backup current database
log "Creating database backup..."
docker-compose -f "$COMPOSE_FILE" exec -T postgres pg_dump -U "$DB_USER" "$DB_NAME" > "$BACKUP_DIR/backup_$(date +%Y%m%d_%H%M%S).sql" 2>/dev/null || warn "Could not create database backup"

# Pull latest images
log "Pulling latest images..."
docker-compose -f "$COMPOSE_FILE" pull

# Stop current services
log "Stopping current services..."
docker-compose -f "$COMPOSE_FILE" down

# Start services
log "Starting services..."
docker-compose -f "$COMPOSE_FILE" up -d

# Wait for services to be healthy
log "Waiting for services to be healthy..."
sleep 30

# Check service health
log "Checking service health..."
if docker-compose -f "$COMPOSE_FILE" ps | grep -q "unhealthy"; then
    error "Some services are unhealthy"
    docker-compose -f "$COMPOSE_FILE" ps
    exit 1
fi

# Run database migrations if needed
log "Running database migrations..."
docker-compose -f "$COMPOSE_FILE" exec -T api alembic upgrade head 2>/dev/null || warn "Could not run migrations"

# Test API health
log "Testing API health..."
if curl -f http://localhost:8000/health > /dev/null 2>&1; then
    log "API health check passed"
else
    error "API health check failed"
    exit 1
fi

# Cleanup old images
log "Cleaning up old images..."
docker image prune -f

# Cleanup old backups (keep last 7 days)
log "Cleaning up old backups..."
find "$BACKUP_DIR" -name "backup_*.sql" -mtime +7 -delete

log "Deployment completed successfully!"
log "Services are running and healthy"
log "API is accessible at http://localhost:8000"
