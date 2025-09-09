# Kiraayepe Production Deployment Guide

This guide covers the production deployment of the Kiraayepe application using Docker and Docker Compose.

## Prerequisites

- Docker Engine 20.10+
- Docker Compose 2.0+
- At least 4GB RAM and 2 CPU cores
- SSL certificates for HTTPS
- Domain name configured

## Quick Start

### 1. Clone and Setup

```bash
git clone <your-repo-url>
cd backend
cp production.env.template .env.production
# Edit .env.production with your actual values
```

### 2. Configure Environment Variables

Edit `.env.production` with your production values:

```bash
# Database
DB_NAME=kiraayepe
DB_USER=kiraayepe_user
DB_PASSWORD=your_secure_password

# Redis
REDIS_PASSWORD=your_secure_redis_password

# Security
SECRET_KEY=your_very_long_secret_key
AUTH0_DOMAIN=your-domain.auth0.com
# ... other variables
```

### 3. SSL Certificates

Place your SSL certificates in the `nginx/ssl/` directory:
- `nginx/ssl/certificate.crt` - Your SSL certificate
- `nginx/ssl/private.key` - Your private key

### 4. Deploy

```bash
# Start all services
docker-compose -f docker-compose.prod.yml up -d

# Check status
docker-compose -f docker-compose.prod.yml ps

# View logs
docker-compose -f docker-compose.prod.yml logs -f
```

## Production Configuration

### Docker Compose Files

- `docker-compose.yml` - Development/Staging
- `docker-compose.prod.yml` - Production with security features

### Key Production Features

- **Security**: Non-root user, limited port exposure
- **Health Checks**: All services have health monitoring
- **Resource Limits**: CPU and memory constraints
- **SSL Termination**: Nginx handles HTTPS
- **Rate Limiting**: API protection against abuse
- **Logging**: Structured logging with rotation

### Service Architecture

```
Internet → Nginx (SSL) → API (FastAPI) → PostgreSQL + Redis
```

## GitLab CI/CD Pipeline

The project includes a comprehensive GitLab CI/CD pipeline:

### Pipeline Stages

1. **Test**: Unit tests, security scans, dependency checks
2. **Build**: Docker image building and registry push
3. **Deploy Staging**: Manual deployment to staging environment
4. **Deploy Production**: Manual deployment to production

### Required GitLab Variables

Set these in your GitLab project settings:

```bash
# Staging
STAGING_SSH_PRIVATE_KEY
STAGING_SSH_HOST
STAGING_SSH_USER
STAGING_DEPLOY_PATH

# Production
PRODUCTION_SSH_PRIVATE_KEY
PRODUCTION_SSH_HOST
PRODUCTION_SSH_USER
PRODUCTION_DEPLOY_PATH

# Registry
CI_REGISTRY
CI_REGISTRY_USER
CI_REGISTRY_PASSWORD
```

## Monitoring and Maintenance

### Health Checks

- API: `GET /health`
- Database: PostgreSQL readiness check
- Redis: Ping command
- Nginx: Health endpoint check

### Logs

```bash
# Application logs
docker-compose -f docker-compose.prod.yml logs -f api

# Nginx logs
docker-compose -f docker-compose.prod.yml logs -f nginx

# Database logs
docker-compose -f docker-compose.prod.yml logs -f postgres
```

### Backup

```bash
# Database backup
docker-compose -f docker-compose.prod.yml exec postgres pg_dump -U kiraayepe_user kiraayepe > backup.sql

# Automated backup script
./scripts/deploy-production.sh
```

### Updates

```bash
# Pull latest images
docker-compose -f docker-compose.prod.yml pull

# Restart services
docker-compose -f docker-compose.prod.yml up -d

# Run migrations
docker-compose -f docker-compose.prod.yml exec api alembic upgrade head
```

## Security Considerations

### Network Security

- Services only bind to localhost (127.0.0.1)
- Internal communication via Docker network
- Nginx as reverse proxy with SSL termination

### Application Security

- Non-root user execution
- Environment variable configuration
- Rate limiting on API endpoints
- Security headers via Nginx

### Database Security

- Dedicated database user
- Strong password requirements
- No external access (only via Docker network)

## Troubleshooting

### Common Issues

1. **Port conflicts**: Ensure ports 80, 443, 5432, 6379 are available
2. **Permission errors**: Check file ownership and Docker user setup
3. **SSL errors**: Verify certificate paths and permissions
4. **Database connection**: Check environment variables and network connectivity

### Debug Commands

```bash
# Check service status
docker-compose -f docker-compose.prod.yml ps

# View service logs
docker-compose -f docker-compose.prod.yml logs <service-name>

# Access service shell
docker-compose -f docker-compose.prod.yml exec <service-name> sh

# Check network connectivity
docker-compose -f docker-compose.prod.yml exec api ping postgres
```

### Performance Tuning

- Adjust `WORKER_COUNT` based on CPU cores
- Monitor memory usage and adjust limits
- Use connection pooling for database
- Enable Redis caching for frequently accessed data

## Support

For deployment issues:
1. Check the logs first
2. Verify environment variables
3. Ensure all prerequisites are met
4. Review the troubleshooting section above

## License

This deployment configuration is part of the Kiraayepe project.
