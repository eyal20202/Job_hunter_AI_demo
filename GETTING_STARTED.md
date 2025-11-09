# Getting Started with Personal Job Hunter AI

This guide will help you set up and run the Personal Job Hunter AI platform on your local machine.

## Prerequisites

- Docker and Docker Compose installed
- Git
- At least 4GB RAM available for Docker
- Internet connection for downloading dependencies and scraping jobs

## Quick Start

### 1. Clone the Repository

```bash
git clone <repository-url>
cd job-hunter
```

### 2. Configure Environment Variables

Create a `.env` file in the root directory:

```bash
# Copy the example file
cp .env.example .env

# Edit .env with your preferred settings
# At minimum, change the SECRET_KEY for production use
```

### 3. Start the Application

**Linux/Mac:**
```bash
chmod +x setup.sh
./setup.sh
```

**Windows:**
```bash
setup.bat
```

**Manual Setup:**
```bash
# Build and start all services
docker-compose up -d --build

# Initialize database
docker-compose exec backend python -m app.scripts.init_db

# Run migrations
docker-compose exec backend alembic upgrade head
```

### 4. Access the Application

- **Frontend**: http://localhost:3000
- **Backend API**: http://localhost:8000
- **API Documentation**: http://localhost:8000/docs
- **RabbitMQ Management**: http://localhost:15672 (user: jobhunter, pass: jobhunter123)
- **MinIO Console**: http://localhost:9001 (user: minioadmin, pass: minioadmin123)

### 5. Create Your First Account

1. Open http://localhost:3000
2. Click "Register" to create an account
3. Login with your credentials
4. Upload your resume (PDF or DOCX)
5. Browse matched jobs

## Development

### Backend Development

```bash
# Access backend container
docker-compose exec backend bash

# Run tests
pytest

# Create database migration
alembic revision --autogenerate -m "description"

# Apply migrations
alembic upgrade head
```

### Frontend Development

```bash
# Access frontend container
docker-compose exec frontend sh

# Install new packages
npm install <package-name>
```

### Viewing Logs

```bash
# All services
docker-compose logs -f

# Specific service
docker-compose logs -f backend
docker-compose logs -f celery-worker
```

## Running Job Scraping

Job scraping runs asynchronously via Celery. To trigger scraping:

```bash
# Via Python (in backend container)
docker-compose exec backend python
>>> from app.tasks.job_scraping import scrape_all_sources_task
>>> scrape_all_sources_task.delay("software engineer", "Israel")

# Or via API (requires authentication)
curl -X POST http://localhost:8000/api/v1/jobs/scrape \
  -H "Authorization: Bearer YOUR_TOKEN" \
  -H "Content-Type: application/json" \
  -d '{"source": "alljobs", "query": "software engineer"}'
```

## Troubleshooting

### Database Connection Issues

```bash
# Check if PostgreSQL is running
docker-compose ps postgres

# Check PostgreSQL logs
docker-compose logs postgres

# Reset database (WARNING: deletes all data)
docker-compose down -v
docker-compose up -d postgres
docker-compose exec backend python -m app.scripts.init_db
```

### Services Not Starting

```bash
# Check service status
docker-compose ps

# View logs
docker-compose logs <service-name>

# Restart a specific service
docker-compose restart <service-name>
```

### Port Already in Use

If ports 3000, 8000, 5432, etc. are already in use:

1. Edit `docker-compose.yml` to change port mappings
2. Update frontend `.env` if you change the backend port
3. Restart services: `docker-compose restart`

### MinIO Access Issues

```bash
# Check MinIO logs
docker-compose logs minio

# Access MinIO console at http://localhost:9001
# Create bucket manually if needed
```

## Next Steps

1. **Upload Your Resume**: Go to the Resume page and upload your CV
2. **Browse Jobs**: Check the Jobs page for available positions
3. **View Matched Jobs**: See jobs that match your resume with AI-powered matching scores
4. **Track Applications**: Monitor your application status in the Applications page

## Production Deployment

For production deployment:

1. Change all default passwords in `.env`
2. Set `DEBUG=False` and `ENVIRONMENT=production`
3. Use a strong `SECRET_KEY`
4. Set up proper SSL/TLS certificates
5. Configure firewall rules
6. Set up regular backups for PostgreSQL
7. Monitor logs and set up alerting

## Support

For issues, questions, or contributions, please open an issue on GitHub.

## License

MIT License - see LICENSE file for details

