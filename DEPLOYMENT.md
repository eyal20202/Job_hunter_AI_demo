# Deployment Guide

## Production Deployment Checklist

### 1. Environment Configuration

Update `.env` file with production values:

```bash
# Security
SECRET_KEY=<generate-strong-random-key>
DEBUG=False
ENVIRONMENT=production

# Database
POSTGRES_USER=<secure-username>
POSTGRES_PASSWORD=<strong-password>
POSTGRES_DB=jobhunter_prod

# MinIO
MINIO_ROOT_USER=<secure-username>
MINIO_ROOT_PASSWORD=<strong-password>

# RabbitMQ
RABBITMQ_USER=<secure-username>
RABBITMQ_PASS=<strong-password>

# CORS - Update with your domain
CORS_ORIGINS=["https://yourdomain.com"]
```

### 2. Generate Secret Key

```bash
# Python
python -c "import secrets; print(secrets.token_urlsafe(32))"

# OpenSSL
openssl rand -hex 32
```

### 3. Database Backups

Set up regular backups:

```bash
# Backup script
docker-compose exec postgres pg_dump -U jobhunter jobhunter > backup_$(date +%Y%m%d).sql

# Restore
docker-compose exec -T postgres psql -U jobhunter jobhunter < backup_20240101.sql
```

### 4. SSL/TLS Configuration

Update `nginx/nginx.conf` with SSL certificates:

```nginx
server {
    listen 443 ssl http2;
    server_name yourdomain.com;
    
    ssl_certificate /path/to/cert.pem;
    ssl_certificate_key /path/to/key.pem;
    
    # ... rest of configuration
}
```

### 5. Firewall Configuration

```bash
# Allow only necessary ports
ufw allow 80/tcp   # HTTP
ufw allow 443/tcp  # HTTPS
ufw allow 22/tcp   # SSH
ufw enable
```

### 6. Monitoring

Set up monitoring for:
- Service health
- Database performance
- Disk space
- Memory usage
- Application logs

### 7. Scaling

For higher load:

```yaml
# docker-compose.yml
services:
  backend:
    deploy:
      replicas: 3
  celery-worker:
    deploy:
      replicas: 2
```

### 8. Resource Limits

Set resource limits in `docker-compose.yml`:

```yaml
services:
  backend:
    deploy:
      resources:
        limits:
          cpus: '2'
          memory: 2G
        reservations:
          cpus: '1'
          memory: 1G
```

## Docker Production Build

```bash
# Build production images
docker-compose -f docker-compose.yml build

# Start services
docker-compose -f docker-compose.yml up -d

# View logs
docker-compose logs -f
```

## Health Checks

All services include health checks. Monitor with:

```bash
docker-compose ps
```

## Updates and Maintenance

### Update Application

```bash
# Pull latest changes
git pull

# Rebuild and restart
docker-compose build
docker-compose up -d

# Run migrations
docker-compose exec backend alembic upgrade head
```

### Database Migrations

```bash
# Create migration
docker-compose exec backend alembic revision --autogenerate -m "description"

# Apply migration
docker-compose exec backend alembic upgrade head

# Rollback
docker-compose exec backend alembic downgrade -1
```

## Troubleshooting

### Service Won't Start

1. Check logs: `docker-compose logs <service-name>`
2. Check resources: `docker stats`
3. Check disk space: `df -h`

### Database Issues

1. Check connection: `docker-compose exec postgres psql -U jobhunter -d jobhunter`
2. Check logs: `docker-compose logs postgres`
3. Verify credentials in `.env`

### Performance Issues

1. Monitor resources: `docker stats`
2. Check database queries
3. Review Celery task queue
4. Check ElasticSearch performance

## Security Hardening

1. **Change all default passwords**
2. **Use strong secret keys**
3. **Enable HTTPS only**
4. **Set up firewall rules**
5. **Regular security updates**
6. **Monitor logs for suspicious activity**
7. **Limit API rate limiting**

## Automation & Auto-Apply Configuration

### job_search.yaml

The backend reads automation defaults from `backend/config/job_search.yaml` (copy the example file).
Key sections:

- `credentials`: provider credentials or cookies (e.g. LinkedIn email/password, AllJobs cookies).
- `browser_settings`: headless mode, user agent, page timeout for Playwright automation.
- `automation_settings`: enable/disable scheduler, default interval (minutes), whether to run immediately on startup.
- `application_settings`: paths to CV / cover letter templates, min match score, max applications per day and per run.

Update the values before deploying, then mount the file via Docker bind mount or bake into the image.

```bash
cp backend/config/job_search.example.yaml backend/config/job_search.yaml
vi backend/config/job_search.yaml
```

### Environment variables

Some providers still rely on environment variables:

```
LINKEDIN_EMAIL=service-account@example.com
LINKEDIN_PASSWORD=...
ALLJOBS_COOKIES="SESSION=..."
DRUSHIM_COOKIES="SESSION=..."
JOBMASTER_COOKIES="SESSION=..."
COMEET_API_TOKEN="..."
INDEED_SESSION_COOKIE="..."
```

Values from `.env` override those defined in `job_search.yaml`.

### Celery automation task

`celery_app.conf.beat_schedule` now includes `automation.run_due_sessions`, executed every 15 minutes.
Ensure the `celery-beat` service is running in production:

```bash
docker-compose up -d celery-beat
```

### Auto-Apply Playwright drivers

- The auto-apply providers launch Chromium via Playwright. Install browser binaries during image build (`playwright install chromium`).
- Provide the CV file and cover-letter template in paths defined in `job_search.yaml`.
- LinkedIn automation requires a dedicated account with Easy Apply enabled. Two-factor prompts will pause the flow.
- For Israeli boards (AllJobs/Drushim/JobMaster), supply authenticated cookies; the automation uploads the CV and attempts to submit the form.

Review Playwright logs in the Celery worker output when debugging automation runs.
8. **Use environment variables for secrets**
9. **Regular backups**
10. **Keep dependencies updated**

## Backup Strategy

### Daily Backups

```bash
# Database backup
docker-compose exec postgres pg_dump -U jobhunter jobhunter | gzip > backups/db_$(date +%Y%m%d).sql.gz

# MinIO backup (if using volumes)
tar -czf backups/minio_$(date +%Y%m%d).tar.gz /var/lib/docker/volumes/jobhunter_minio-data/

# Application code backup
git archive --format=tar.gz --output=backups/code_$(date +%Y%m%d).tar.gz HEAD
```

### Restore from Backup

```bash
# Database restore
gunzip < backups/db_20240101.sql.gz | docker-compose exec -T postgres psql -U jobhunter jobhunter

# MinIO restore
tar -xzf backups/minio_20240101.tar.gz -C /var/lib/docker/volumes/jobhunter_minio-data/
```

## Load Balancing (Future)

For production at scale, consider:
- Nginx load balancer
- Multiple backend instances
- Database read replicas
- CDN for static assets
- Kubernetes orchestration

## Local Development

### Environment variables

Create a file `backend/.env` (not committed) with the following keys:

```
POSTGRES_USER=jobhunter
POSTGRES_PASSWORD=jobhunter123
POSTGRES_DB=jobhunter
SECRET_KEY=<replace-with-strong-secret>
ACCESS_TOKEN_EXPIRE_MINUTES=60
MINIO_ROOT_USER=minioadmin
MINIO_ROOT_PASSWORD=minioadmin123
LINKEDIN_EMAIL=<service-account-email>
LINKEDIN_PASSWORD=<service-account-password>
MEDULLA_EMAIL=<service-account-email>
MEDULLA_PASSWORD=<service-account-password>
STARTUP_ISRAEL_EMAIL=<service-account-email>
STARTUP_ISRAEL_PASSWORD=<service-account-password>
ADZUNA_APP_ID=<provided-app-id>
ADZUNA_APP_KEY=<provided-app-key>
ADZUNA_COUNTRY=il
DEFAULT_SEARCH_LOCATION=Israel
SCRAPING_DELAY_MIN=1
SCRAPING_DELAY_MAX=5
WATCHFILES_DEBOUNCE=200
CHOKIDAR_USEPOLLING=true
WATCHPACK_POLLING=true
```

### Restarting the stack

After updating secrets:

```
docker-compose down
docker system prune -af   # optional cleanup
docker-compose up -d --build
docker-compose exec backend python scripts/run_live_search.py
docker-compose exec backend pytest
```

This populates the database with live results and verifies the backend.

