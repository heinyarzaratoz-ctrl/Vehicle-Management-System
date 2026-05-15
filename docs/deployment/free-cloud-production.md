# Free Cloud Production Deployment

This guide maps the VMS project to the free-production setup from the PDF:

- Frontend: Vercel
- Backend API: Render
- Database: Supabase PostgreSQL
- File storage: Cloudinary
- DNS/SSL: Cloudflare
- Monitoring: UptimeRobot

## Backend

Use `backend/.env.production.example` as the Render environment variable checklist.

Required production values:

- `ENVIRONMENT=production`
- `DEBUG=false`
- `SECRET_KEY=<long random secret>`
- `DATABASE_URL=<Supabase PostgreSQL SQLAlchemy URL>`
- `CORS_ORIGINS=https://<your-vercel-domain>`
- `CORS_ORIGIN_REGEX=` blank
- `SEED_DATA_ON_STARTUP=false`
- `ALLOW_PUBLIC_REGISTRATION=false`
- `RATE_LIMIT_ENABLED=true`
- `STORAGE_BACKEND=cloudinary`
- Cloudinary credentials

Render settings:

- Build command: `pip install -r requirements.txt`
- Start command: `gunicorn app.main:app -k uvicorn.workers.UvicornWorker --workers 2 --timeout 120 --bind 0.0.0.0:$PORT`
- Health check path: `/api/v1/health`
- Optional blueprint: `render.yaml` is included, but secret values must still be entered in Render.

Run migrations before opening traffic:

```bash
cd backend
alembic upgrade head
```

Run production guardrail tests before deployment:

```bash
cd backend
pytest
```

## Frontend

Use `web/.env.production.example` as the Vercel environment variable checklist.

Required value:

```text
VITE_API_BASE_URL=https://<your-render-api>
```

Vercel settings:

- Framework preset: Vite
- Build command: `npm run build`
- Output directory: `dist`

## Mobile

Build production mobile apps with the deployed backend URL:

```bash
flutter build apk --release --dart-define=API_BASE_URL=https://<your-render-api>
flutter build appbundle --release --dart-define=API_BASE_URL=https://<your-render-api>
```

## Security Gates

Do not deploy unless all of these are true:

- Production environment does not use default seed passwords.
- Production seed data is disabled.
- Public registration is disabled.
- CORS allows only the production frontend domain.
- Uploads are limited by size and file extension.
- Rate limiting is enabled.
- `/api/v1/health` returns `{"status":"ok"}`.
- `/api/v1/ops/ready` reports database readiness.
- `/api/v1/ops/metrics` is reachable by internal monitoring.
- Database backups are enabled in Supabase.
- UptimeRobot monitors `/api/v1/health` every 5 minutes.

## API Versioning

Current clients can keep using the legacy `/api/...` routes. New production clients should use `/api/v1/...`.

Examples:

- `/api/v1/auth/login`
- `/api/v1/tasks`
- `/api/v1/trips`
- `/api/v1/vehicle-requests`
- `/api/v1/reports/dashboard`

WebSocket routes are available at both:

- `/ws/trips/{trip_id}`
- `/api/v1/ws/trips/{trip_id}`

## Current Enterprise Path

The repository also supports a Docker/Nginx path for VPS or enterprise hosting. Keep that path for larger deployments, but use this guide when you want the free cloud setup.
