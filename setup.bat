@echo off
REM Setup script for Personal Job Hunter AI (Windows)

echo Setting up Personal Job Hunter AI...

REM Create .env file if it doesn't exist
if not exist .env (
    echo Creating .env file from .env.example...
    copy .env.example .env
    echo Please edit .env file with your configuration
)

REM Create logs directory
if not exist logs mkdir logs

REM Build and start services
echo Building Docker images...
docker-compose build

echo Starting services...
docker-compose up -d

REM Wait for PostgreSQL to be ready
echo Waiting for PostgreSQL to be ready...
timeout /t 10

REM Initialize database
echo Initializing database...
docker-compose exec backend python -m app.scripts.init_db

REM Run migrations
echo Running database migrations...
docker-compose exec backend alembic upgrade head

echo Setup complete!
echo Frontend: http://localhost:3000
echo Backend API: http://localhost:8000
echo API Docs: http://localhost:8000/docs

pause

