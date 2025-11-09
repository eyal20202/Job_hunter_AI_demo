# Personal Job Hunter AI - Project Summary

## Overview

Personal Job Hunter AI is a comprehensive, Docker-based intelligent job hunting automation platform that helps job seekers automatically find, match, customize, and apply to relevant job positions.

## Architecture

### Backend (FastAPI)
- **Framework**: FastAPI with Python 3.11+
- **Database**: PostgreSQL for primary data storage
- **Search**: ElasticSearch for fast job searching
- **Cache**: Redis for caching
- **Queue**: RabbitMQ for message queuing
- **File Storage**: MinIO (S3-compatible) for resume storage
- **Async Tasks**: Celery for background job processing
- **Web Scraping**: Selenium/Playwright for dynamic sites, BeautifulSoup for static sites

### Frontend (React)
- **Framework**: React 18 with Vite
- **UI Library**: Material-UI (MUI)
- **State Management**: React Query for server state
- **Routing**: React Router v6
- **HTTP Client**: Axios

### Infrastructure
- **Orchestration**: Docker Compose
- **Web Server**: Nginx (for production frontend)
- **Browser**: Selenium Chrome (headless) for web scraping

## Core Features

### ✅ Implemented (MVP)

1. **User Management**
   - User registration and login (JWT authentication)
   - Profile management
   - User preferences (location, job type, match threshold)

2. **Resume Management**
   - Resume upload (PDF/DOCX)
   - NLP-based resume parsing
   - Extraction of: name, email, phone, skills, experience, education, languages
   - Multiple resume versions support
   - Storage in MinIO

3. **Job Scraping Framework**
   - Infrastructure for scraping multiple job boards
   - Placeholder implementations for:
     - LinkedIn
     - AllJobs (Israeli job board)
     - JobMaster (Israeli job board)
     - Glassdoor
   - Job deduplication logic
   - Storage in PostgreSQL + ElasticSearch indexing

4. **AI Matching Engine**
   - Skill matching (keyword + semantic similarity)
   - Experience level matching
   - Location preferences matching
   - Job type matching
   - Text similarity using TF-IDF and cosine similarity
   - Weighted scoring system
   - Configurable match threshold

5. **Application Tracking**
   - Manual application creation
   - Application status tracking (pending, submitted, rejected, interview, offer)
   - Match score calculation per application
   - Application history

6. **Dashboard**
   - Statistics overview (total applications, pending, interviews, matched jobs)
   - Job listings with filters
   - Matched jobs display
   - Application tracking

### 🚧 Pending Implementation

1. **Job Scraping (Detailed)**
   - Complete implementations for LinkedIn, AllJobs, JobMaster, Glassdoor
   - CAPTCHA handling
   - Proxy rotation
   - Rate limiting strategies
   - Scheduled scraping with Celery Beat

2. **CV Customization**
   - AI-generated tailored CVs per job
   - Skill/experience highlighting
   - Section reordering

3. **Automated Application**
   - Semi-automated form filling
   - Full automated submission (with user approval)
   - Email application handling

## Project Structure

```
job-hunter/
├── backend/                 # FastAPI backend
│   ├── app/
│   │   ├── api/            # API routes
│   │   ├── core/           # Configuration
│   │   ├── models/         # Database models
│   │   ├── schemas/        # Pydantic schemas
│   │   ├── services/       # Business logic
│   │   ├── tasks/          # Celery tasks
│   │   └── utils/          # Utilities
│   ├── alembic/            # Database migrations
│   ├── scripts/            # Utility scripts
│   └── requirements.txt
├── frontend/               # React frontend
│   ├── src/
│   │   ├── components/     # Reusable components
│   │   ├── contexts/       # React contexts
│   │   ├── pages/          # Page components
│   │   ├── services/       # API services
│   │   └── utils/          # Utilities
│   └── package.json
├── nginx/                  # Nginx configuration
├── docker-compose.yml      # Docker orchestration
├── README.md
├── GETTING_STARTED.md
└── CONTRIBUTING.md
```

## Database Schema

### Users
- User accounts with authentication
- Preferences (location, job type, match threshold)

### Resumes
- Resume files (stored in MinIO)
- Parsed structured data (skills, experience, education)

### Jobs
- Job postings from various sources
- Job details (title, company, location, description, requirements)
- Source information and application links

### Job Applications
- Application tracking
- Match scores
- Application status and history

## API Endpoints

### Authentication
- `POST /api/v1/auth/register` - Register new user
- `POST /api/v1/auth/login` - Login
- `GET /api/v1/auth/me` - Get current user

### Users
- `GET /api/v1/users/me` - Get user profile
- `PUT /api/v1/users/me` - Update user profile

### Resumes
- `POST /api/v1/resumes/upload` - Upload resume
- `GET /api/v1/resumes/` - List user resumes
- `GET /api/v1/resumes/{id}` - Get resume
- `DELETE /api/v1/resumes/{id}` - Delete resume

### Jobs
- `GET /api/v1/jobs/` - List jobs (with filters)
- `GET /api/v1/jobs/matched` - Get matched jobs
- `GET /api/v1/jobs/{id}` - Get job details

### Applications
- `POST /api/v1/applications/` - Create application
- `GET /api/v1/applications/` - List applications
- `GET /api/v1/applications/{id}` - Get application
- `PUT /api/v1/applications/{id}` - Update application

## Security Features

- JWT-based authentication
- Password hashing with bcrypt
- CORS configuration
- Input validation with Pydantic
- SQL injection protection (SQLAlchemy ORM)
- Environment variable configuration

## Performance Optimizations

- Redis caching (configured, ready for implementation)
- ElasticSearch for fast job searching
- Async/await for I/O operations
- Celery for background tasks
- Database connection pooling
- Pagination for list endpoints

## Development Roadmap

### Phase 1: Core Infrastructure ✅
- Docker Compose setup
- User authentication
- Basic CV upload and parsing
- Database schema
- Basic frontend

### Phase 2: Job Scraping 🚧
- Complete LinkedIn scraper
- Complete 2-3 additional job boards
- Job deduplication
- Scheduled scraping

### Phase 3: Matching Engine ✅
- CV analysis with NLP
- Job matching algorithm
- Match score calculation
- Dashboard display

### Phase 4: Application & Tracking ✅
- Manual application flow
- Status tracking
- Statistics dashboard
- Notifications (ready for implementation)

### Future Enhancements
- Cover letter generation
- Skill gap analysis
- Company "toxicity" detection
- Gamification features
- Mobile app
- Kubernetes deployment
- CRM integration

## Technology Choices

### Why FastAPI?
- Fast performance (async support)
- Automatic API documentation
- Type hints and validation
- Modern Python features

### Why React?
- Large ecosystem
- Component reusability
- Great developer experience
- Strong community support

### Why Docker Compose?
- Easy local development
- Consistent environments
- Service orchestration
- Production-ready setup

### Why PostgreSQL?
- Robust and reliable
- ACID compliance
- Strong community
- Excellent performance

### Why ElasticSearch?
- Fast full-text search
- Scalable
- Powerful querying
- Good for job search

## Known Limitations

1. **Web Scraping**
   - Sites may change structure (fragile)
   - Rate limiting and IP blocking risks
   - CAPTCHA challenges
   - No official API access

2. **Hebrew Language Support**
   - Basic RTL support needed
   - Hebrew NLP models need to be installed
   - i18n framework needed for full support

3. **Job Scraping Implementations**
   - Placeholder implementations for most scrapers
   - Need site-specific parsing logic
   - Legal considerations for scraping

## Setup Instructions

See [GETTING_STARTED.md](GETTING_STARTED.md) for detailed setup instructions.

## Contributing

See [CONTRIBUTING.md](CONTRIBUTING.md) for contribution guidelines.

## License

MIT License - see [LICENSE](LICENSE) file for details

