#!/bin/bash

# Setup script for Personal Job Hunter AI

echo "Setting up Personal Job Hunter AI..."

# Create .env file if it doesn't exist
if [ ! -f .env ]; then
    echo "Creating .env file from .env.example..."
    cp .env.example .env
    echo "Please edit .env file with your configuration"
fi

# Create logs directory
mkdir -p logs

# Build and start services
echo "Building Docker images..."
docker-compose build

echo "Starting services..."
docker-compose up -d

# Wait for PostgreSQL to be ready
echo "Waiting for PostgreSQL to be ready..."
sleep 10

# Initialize database
echo "Initializing database..."
docker-compose exec backend python -m app.scripts.init_db

# Run migrations
echo "Running database migrations..."
docker-compose exec backend alembic upgrade head

echo "Setup complete!"
echo "Frontend: http://localhost:3000"
echo "Backend API: http://localhost:8000"
echo "API Docs: http://localhost:8000/docs"

