# Personal Job Hunter AI

An open-source, Docker-based intelligent job hunting automation platform that helps job seekers automatically find, match, customize, and apply to relevant job positions.

## Tech Stack

### Backend
- **Language**: Python 3.11+
- **Framework**: FastAPI
- **Architecture**: Microservices (Docker containers)
- **Server**: Uvicorn

### Frontend
- **Framework**: React.js
- **Deployment**: Static SPA served via Nginx

### Databases
- **Primary DB**: PostgreSQL
- **Search/NoSQL**: ElasticSearch
- **Cache**: Redis

### AI/ML Stack
- **NLP Libraries**: SpaCy, Transformers (Hugging Face)
- **ML Libraries**: Scikit-learn

### Infrastructure
- **Queue**: RabbitMQ
- **Async Tasks**: Celery
- **File Storage**: MinIO (S3-compatible)
- **Orchestration**: Docker Compose

## Quick Start

1. **Clone the repository**
   ```bash
   git clone <repository-url>
   cd job-hunter
   ```

2. **Set up environment variables**
   ```bash
   cp .env.example .env
   # Edit .env with your configuration
   ```

3. **Build and start services**
   ```bash
   docker-compose up -d --build
   ```

4. **Access the application**
   - Frontend: http://localhost:3000
   - Backend API: http://localhost:8000
   - API Docs: http://localhost:8000/docs

## Development

### Backend Development
```bash
cd backend
pip install -r requirements.txt
uvicorn app.main:app --reload --host 0.0.0.0 --port 8000
```

### Frontend Development
```bash
cd frontend
npm install
npm start
```

## Project Structure

```
job-hunter/
├── backend/              # FastAPI backend
│   ├── app/
│   │   ├── api/         # API routes
│   │   ├── core/        # Core configuration
│   │   ├── models/      # Database models
│   │   ├── services/    # Business logic
│   │   └── utils/       # Utilities
│   ├── tests/           # Test files
│   └── requirements.txt
├── frontend/            # React frontend
│   ├── src/
│   │   ├── components/
│   │   ├── pages/
│   │   ├── services/
│   │   └── utils/
│   └── package.json
├── docker-compose.yml   # Docker orchestration
└── README.md
```

## System Architecture

```
                           +-----------------------+
                           |       Browser UI      |
                           |    React Frontend     |
                           +-----------+-----------+
                                       |
                                       | REST / SSE
                                       |
                       +---------------v----------------+
                       |        FastAPI Backend         |
                       |  auth, routers, schemas        |
                       +-------+------------+-----------+
                               |            |
                               |            | Celery (tasks API)
                     SQLAlchemy|            |
                               |            |
 +-----------------------------v----+   +---v-------------------------+
 |          PostgreSQL (DB)         |   |       Celery Worker         |
 | jobs / applications / sessions   |   | job_scraping / automation   |
 +------------------+---------------+   +----+------------------------+
                    |                    |    |
                    |                    |    | uses broker/backend
                    |                    |    |
          +---------v---------+     +----v----+-----+
          | Redis (Result     |<--->| RabbitMQ Queue |
          | backend/cache)    |     | Broker         |
          +-------------------+     +---------------+
                    ^
                    |
            +-------+---------+
            | Celery Beat     |
            | (scheduler)     |
            +-----------------+

           +-------------------+        +-------------------+
           |  Selenium Chrome  |        |    MinIO (S3)     |
           |  Remote browser   |        |  CVs / assets     |
           +---------+---------+        +---------+---------+
                     |                          |
                     | via WebDriver           |
                     |                          |
                +----v-----+              +----v------+
                | AutoApply|              | Backend   |
                | Playwright|             | uploads   |
                +----------+              +-----------+

           +-------------------+
           | ElasticSearch     |
           | (future indexing) |
           +-------------------+
                    ^
                    |
                +---+---+
                |Backend|
                +-------+
```

## Features

- ✅ User authentication and profile management
- ✅ CV upload and parsing (NLP-based)
- ✅ Job scraping from multiple sources
- ✅ AI-powered job matching
- ✅ Application tracking
- ✅ Dashboard with statistics

## License

MIT License

