# SupplySync Inventory Control

SupplySync is a Django-based inventory and order management platform built as a REST API. The project manages products, warehouses, suppliers, purchase orders, sales orders, inventory movement, and reporting. It also includes asynchronous task processing using Celery and Redis.

## What this project is

- Django REST Framework backend for inventory control
- JWT authentication via `rest_framework_simplejwt`
- PostgreSQL as the primary database
- Redis used for caching and Celery broker/result backend
- Celery beat for periodic background tasks
- Modular app structure under `apps/` for accounts, warehouses, categories, products, inventory, suppliers, purchase orders, sales orders, and reports
- API schema support with `drf-spectacular`

## Setup

### Prerequisites

- Python 3.11
- Docker and Docker Compose (recommended)
- Git

### Option 1: Docker Compose (recommended)

1. Copy environment example:

```bash
cp .env.example .env
```

2. Start services:

```bash
docker compose up --build
```

Docker Compose will automatically run migrations and create a default admin user during startup via `entrypoint.sh`.

3. Access the API at `http://localhost:8000`

> If you want to run migrations manually, use:
>
> ```bash
docker compose exec web python manage.py migrate
> ```
>
> And to create or update a user manually:
>
> ```bash
docker compose exec web python manage.py createsuperuser
> ```

### Option 2: Local development without Docker

1. Create and activate a Python virtual environment:

```bash
python -m venv .venv
.\.venv\Scripts\activate
```

2. Install dependencies:

```bash
pip install -r requirements.txt
```

3. Copy environment example:

```bash
copy .env.example .env
```

4. Ensure PostgreSQL and Redis are running locally and match `.env` values.

5. Run migrations:

```bash
python manage.py migrate
```

6. Start the development server:

```bash
python manage.py runserver
```

7. Open `http://127.0.0.1:8000`

## Testing

Run tests with pytest:

```bash
pytest
```

If using Docker Compose, run:

```bash
docker compose exec web pytest
```

## File structure

```text
.
├── .env.example
├── Dockerfile
├── docker-compose.yml
├── entrypoint.sh
├── manage.py
├── requirements.txt
├── apps/
│   ├── accounts/
│   ├── categories/
│   ├── inventory/
│   ├── products/
│   ├── purchase_orders/
│   ├── reports/
│   ├── sales_orders/
│   ├── suppliers/
│   └── warehouses/
├── core/
│   ├── models.py
│   ├── serializers.py
│   ├── pagination.py
│   ├── permissions.py
│   └── utils.py
├── supplysync/
│   ├── celery.py
│   ├── wsgi.py
│   └── settings/
│       ├── base.py
│       ├── development.py
│       ├── production.py
│       └── testing.py
└── tests/
```

## Project flow

The primary runtime flow is:

1. Client sends an HTTP request to the Django web server
2. Django REST Framework authenticates and authorizes the request
3. Request is routed to the matching app view
4. Serializer and service logic validate and process the request
5. Data is persisted in PostgreSQL and optionally cached in Redis
6. Background jobs are executed by Celery workers

### Mermaid diagram

```mermaid
flowchart TD
  Client[Client / API Consumer] -->|HTTP request| Web[Web Server / Django]
  Web -->|JWT auth + routing| View[DRF View / ViewSet]
  View -->|validate/serialize| Serializer[Serializer]
  Serializer -->|use service layer| Service[Service / Business Logic]
  Service -->|read/write| Postgres[(PostgreSQL)]
  Service -->|cache or lookup| Redis[(Redis Cache)]
  Service -->|enqueue tasks| CeleryQueue[(Celery Broker)]
  CeleryQueue -->|execute tasks| Worker[Celery Worker]
  Worker -->|persist results| Postgres
  Worker -->|cache update| Redis
  Web -->|OpenAPI schema| API[drf-spectacular]
```

## Notes

- `manage.py` uses `supplysync.settings.development` by default.
- `docker-compose.yml` defines services for `postgres`, `redis`, `web`, `celery_worker`, and `celery_beat`.
- The app is designed as an API-first inventory management backend, with most behavior implemented in the `apps/` packages.
