# Verification Checklist

Use this checklist to verify that everything is working correctly after setup.

## Pre-Setup

- [ ] Docker and Docker Compose are installed
- [ ] At least 4GB RAM available
- [ ] Ports 3000, 8000, 5432, 6379, 5672, 9200, 9000, 9001 are available

## Environment Setup

- [ ] `.env` file created from `.env.example`
- [ ] `SECRET_KEY` changed to a secure random value
- [ ] Database credentials set
- [ ] MinIO credentials set
- [ ] RabbitMQ credentials set

## Docker Services

- [ ] All services start without errors: `docker-compose up -d`
- [ ] PostgreSQL is healthy: `docker-compose ps postgres`
- [ ] Redis is healthy: `docker-compose ps redis`
- [ ] RabbitMQ is healthy: `docker-compose ps rabbitmq`
- [ ] ElasticSearch is healthy: `docker-compose ps elasticsearch`
- [ ] MinIO is healthy: `docker-compose ps minio`
- [ ] Backend is running: `docker-compose ps backend`
- [ ] Frontend is running: `docker-compose ps frontend`
- [ ] Celery worker is running: `docker-compose ps celery-worker`

## Database

- [ ] Database initialized: `docker-compose exec backend python -m app.scripts.init_db`
- [ ] Migrations applied: `docker-compose exec backend alembic upgrade head`
- [ ] Can connect to database: `docker-compose exec postgres psql -U jobhunter -d jobhunter`

## Backend API

- [ ] API is accessible: `curl http://localhost:8000/health`
- [ ] API docs available: Open http://localhost:8000/docs
- [ ] Can register user: `POST /api/v1/auth/register`
- [ ] Can login: `POST /api/v1/auth/login`
- [ ] Can get current user: `GET /api/v1/auth/me` (with token)

## Frontend

- [ ] Frontend is accessible: Open http://localhost:3000
- [ ] Can see login page
- [ ] Can register new user
- [ ] Can login with credentials
- [ ] Can access dashboard after login
- [ ] Can navigate to all pages (Jobs, Applications, Resume)

## Resume Upload

- [ ] Can upload PDF resume
- [ ] Can upload DOCX resume
- [ ] Resume is parsed correctly
- [ ] Skills are extracted
- [ ] Experience is extracted
- [ ] Education is extracted

## Job Matching

- [ ] Can view matched jobs (after uploading resume)
- [ ] Match scores are calculated
- [ ] Jobs are sorted by match score
- [ ] Can filter jobs by location
- [ ] Can filter jobs by job type

## Job Applications

- [ ] Can create application for a job
- [ ] Application status is tracked
- [ ] Can update application status
- [ ] Can view application history

## Services Integration

- [ ] MinIO console accessible: http://localhost:9001
- [ ] RabbitMQ management accessible: http://localhost:15672
- [ ] ElasticSearch accessible: `curl http://localhost:9200`
- [ ] Jobs are indexed in ElasticSearch (after scraping)

## Error Handling

- [ ] Application handles MinIO unavailable gracefully
- [ ] Application handles ElasticSearch unavailable gracefully
- [ ] Invalid file types are rejected
- [ ] Authentication required for protected endpoints
- [ ] Proper error messages are shown

## Performance

- [ ] API responses are fast (< 500ms)
- [ ] Frontend loads quickly
- [ ] No memory leaks
- [ ] Database queries are optimized

## Logs

- [ ] Backend logs are readable: `docker-compose logs backend`
- [ ] Celery logs are readable: `docker-compose logs celery-worker`
- [ ] No critical errors in logs
- [ ] Error messages are descriptive

## Security

- [ ] Passwords are hashed
- [ ] JWT tokens are working
- [ ] CORS is configured correctly
- [ ] Environment variables are not exposed
- [ ] Default passwords are changed

## Documentation

- [ ] README.md is clear
- [ ] GETTING_STARTED.md has all steps
- [ ] API documentation is complete
- [ ] Code is commented where needed

## Troubleshooting

If something doesn't work:

1. Check logs: `docker-compose logs <service-name>`
2. Check service status: `docker-compose ps`
3. Restart services: `docker-compose restart <service-name>`
4. Rebuild if needed: `docker-compose up -d --build`
5. Check environment variables: `docker-compose exec backend env | grep -E "(DATABASE|REDIS|MINIO)"`

## Next Steps After Verification

1. Install spaCy models: `docker-compose exec backend python -m spacy download en_core_web_sm`
2. Complete job scraper implementations
3. Add more test data
4. Configure scheduled job scraping
5. Set up monitoring and alerting

