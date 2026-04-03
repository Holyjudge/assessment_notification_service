# Design Document — Notification Service

## High-Level Architecture
```
Client
  │
  ▼
FastAPI App (REST API)
  │
  ├── Validates request (Pydantic)
  ├── Checks idempotency key (PostgreSQL)
  ├── Checks rate limit (Redis)
  ├── Resolves template (PostgreSQL)
  ├── Checks user preferences (PostgreSQL)
  ├── Writes Notification record → status: pending
  └── Enqueues Celery task (Redis broker)

Celery Worker (async processor)
  │
  ├── Picks up task by priority (critical=9, high=7, normal=5, low=1)
  ├── Calls channel dispatcher (Email / SMS / Push — mocked)
  │     └── Wrapped in Circuit Breaker
  ├── On success → updates status: sent, fires webhooks
  └── On failure → exponential backoff retry (max 3), then status: failed
```

## Database Schema

### notifications
Stores every notification dispatched. One row per channel per request.

| Column | Type | Notes |
|---|---|---|
| id | UUID | Primary key |
| user_id | VARCHAR | Reference to external user |
| channel | ENUM | email, sms, push |
| priority | ENUM | critical, high, normal, low |
| status | ENUM | pending, sent, delivered, failed |
| subject | VARCHAR | Optional, used for email |
| body | TEXT | Rendered message content |
| template_id | VARCHAR | Name of template used |
| template_vars | JSON | Variables passed to template |
| idempotency_key | VARCHAR | Unique, indexed, nullable |
| retry_count | INT | Incremented on each retry |
| error_message | TEXT | Last failure reason |
| metadata | JSON | Arbitrary caller-provided data |
| created_at | TIMESTAMP | |
| sent_at | TIMESTAMP | Set when status becomes sent |

### user_preferences
One row per user. Controls which channels are enabled.

| Column | Type | Notes |
|---|---|---|
| id | UUID | Primary key |
| user_id | VARCHAR | Unique, indexed |
| email_enabled | BOOLEAN | Default true |
| sms_enabled | BOOLEAN | Default true |
| push_enabled | BOOLEAN | Default true |

### templates
Reusable message templates with variable substitution syntax `{{var}}`.

| Column | Type | Notes |
|---|---|---|
| id | UUID | Primary key |
| name | VARCHAR | Unique, used as lookup key |
| subject | VARCHAR | Optional subject line |
| body | TEXT | Template body with `{{var}}` placeholders |
| channel | VARCHAR | Target channel |
| is_active | BOOLEAN | Soft delete flag |

### webhooks
Client-registered URLs to receive delivery status callbacks.

| Column | Type | Notes |
|---|---|---|
| id | UUID | Primary key |
| user_id | VARCHAR | Indexed |
| url | TEXT | Callback endpoint |
| secret | VARCHAR | Optional HMAC signing secret |
| is_active | BOOLEAN | Soft delete flag |

## Failure Handling and Retries

When a channel dispatch fails, the worker increments `retry_count` and re-enqueues the task with exponential backoff: `delay = 2^retry_count` seconds (2s, 4s, 8s). After 3 retries the notification is marked `failed` with the error message stored for debugging.

The Circuit Breaker pattern wraps each channel dispatcher. After 5 consecutive failures, the breaker opens and rejects calls for 30 seconds before entering half-open state. This prevents a degraded provider from blocking the worker pool.

No notification is ever silently dropped. All failures are persisted to the database with their error message and retry count, and are visible via the GET `/notifications/{id}` endpoint.

## Scalability

- **API layer**: FastAPI with async SQLAlchemy allows high concurrency on a single instance. Multiple instances can run behind a load balancer with no shared state (state lives in PostgreSQL and Redis).
- **Worker layer**: Celery workers are horizontally scalable. Adding more worker processes/containers directly increases throughput.
- **Queue**: Redis-backed priority queue ensures critical notifications are processed first even under load.
- **Database**: The connection pool is configured with `pool_size=20, max_overflow=40` per instance. For higher scale, PgBouncer can be added as a connection pooler in front of PostgreSQL.
- **Rate limiting**: Redis-backed per-user counters add negligible latency and scale independently of the database.

## Trade-offs

| Decision | Trade-off |
|---|---|
| Celery over asyncio tasks | Celery adds operational complexity (Redis broker, separate worker process) but gives persistence, retries, and priority queues that in-process async tasks cannot provide |
| One notification row per channel | Increases row count but gives precise per-channel tracking, status, and retry state |
| Template storage in DB | Slightly more overhead than in-memory but survives restarts and supports updates without redeployment |
| Redis rate limiting | Requires Redis dependency but is horizontally consistent across multiple API instances |
| Mocked providers | Keeps the assessment focused on service architecture rather than third-party credential management |
| Soft deletes for webhooks | `is_active=False` instead of DELETE preserves audit history |