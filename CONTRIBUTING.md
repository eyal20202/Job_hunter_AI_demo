# Contributing to Personal Job Hunter AI

Thank you for your interest in contributing to Personal Job Hunter AI!

## Development Setup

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

3. **Start development environment**
   ```bash
   docker-compose up -d
   ```

4. **Initialize database**
   ```bash
   docker-compose exec backend python -m app.scripts.init_db
   docker-compose exec backend alembic upgrade head
   ```

## Code Style

### Python (Backend)
- Follow PEP 8
- Use type hints
- Write docstrings for functions and classes
- Maximum line length: 100 characters

### JavaScript/React (Frontend)
- Use ESLint configuration
- Follow React best practices
- Use functional components with hooks

## Testing

- Write unit tests for new features
- Run tests before submitting PR:
  ```bash
  docker-compose exec backend pytest
  ```

## Pull Request Process

1. Create a feature branch
2. Make your changes
3. Write/update tests
4. Update documentation if needed
5. Submit a pull request

## Questions?

Feel free to open an issue for any questions or suggestions!

