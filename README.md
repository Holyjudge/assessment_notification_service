# Notification Service

A production-grade, multi-channel notification service built with FastAPI, PostgreSQL, Redis, and Celery.

## Tech Stack

| Component | Choice | Rationale |
|---|---|---|
| Framework | FastAPI | Async-native, auto OpenAPI docs, Pydantic validation |
| Database | PostgreSQL | ACID compliance, relational integrity, JSON support |
| ORM | SQLAlchemy 2.0 (async) | Native async, clean declarative models |
| Migrations | Alembic | Industry standard for SQLAlchemy projects |
| Queue/Worker | Celery + Redis | Persistent priority queues, retry support |
| Rate Limiting | Custom Redis-backed | Per-user sliding window counter |
| Retry Logic | Tenacity + Celery retry | Exponential backoff, configurable max retries |
| Circuit Breaker | Custom implementation | Protects against cascading channel failures |
| Logging | Structlog | Structured JSON logs for observability |
| Testing | Pytest + HTTPX | Async-compatible integration tests |

## Project Structure
```
app/
├── api/          # Route handlers (controllers)
├── services/     # Business logic layer
├── repositories/ # Data access layer
├── models/       # SQLAlchemy ORM models
├── schemas/      # Pydantic request/response schemas
├── workers/      # Celery async task workers
└── utils/        # Logger and shared utilities
```

## Setup Instructions (Local Development)

### Prerequisites
- Python 3.11
- Docker Desktop

### Steps

1. Clone the repository and navigate into it:
```bash
git clone <your-repo-url>
cd assessment_notification_service
```

2. Create and activate a virtual environment:
```bash
py -3.11 -m venv venv
venv\Scripts\activate  # Windows
source venv/bin/activate  # macOS/Linux
```

3. Install dependencies:
```bash
pip install -r requirements.txt
```

4. Copy the example env file and configure it:
```bash
cp .env.example .env
```

5. Start PostgreSQL and Redis with Docker:
```bash
docker-compose up db redis -d
```

6. Run database migrations:
```bash
alembic upgrade head
```

7. Start the FastAPI application:
```bash
uvicorn app.main:app --reload
```

8. In a separate terminal, start the Celery worker:
```bash
celery -A app.workers.notification_worker.celery_app worker --loglevel=info --concurrency=4
```

### Running with Docker Compose (full stack)
```bash
docker-compose up --build
```

This starts the API, Celery worker, PostgreSQL, and Redis together.

## Running Tests
```bash
pytest tests/ -v
```

Tests use the real PostgreSQL database with isolated sessions per test (tables are created and dropped per test function).

## API Documentation

Once the server is running, visit:
- Swagger UI: http://localhost:8000/docs
- ReDoc: http://localhost:8000/redoc
- OpenAPI JSON: http://localhost:8000/openapi.json

### Core Endpoints

| Method | Endpoint | Description |
|---|---|---|
| POST | /notifications | Send a notification |
| POST | /notifications/batch | Send to multiple users |
| GET | /notifications/{id} | Get notification status |
| GET | /users/{userId}/notifications | Get user notification history |
| POST | /users/{userId}/preferences | Set channel preferences |
| GET | /users/{userId}/preferences | Get channel preferences |
| POST | /users/{userId}/webhooks | Register a webhook |
| GET | /users/{userId}/webhooks | List webhooks |
| DELETE | /users/{userId}/webhooks/{id} | Delete a webhook |
| POST | /templates | Create a message template |
| GET | /templates | List all templates |
| PATCH | /templates/{id} | Update a template |
| GET | /analytics/notifications | Get delivery analytics |
| GET | /health | Health check |

## Assumptions

- Authentication/authorization is handled by an upstream API gateway. A simple API key model can be added trivially.
- User profile data (name, phone, email address) lives in a separate User Service. This service only stores `userId` as a string reference.
- Template storage is in the database for persistence across restarts.
- External email/SMS/push providers are mocked — the service design focuses on routing, queuing, and reliability rather than third-party integration.
- Idempotency keys are scoped per single-channel requests. Multi-channel requests create one notification per channel and do not apply a shared idempotency key.
- Rate limiting resets on a rolling window basis using Redis TTL.