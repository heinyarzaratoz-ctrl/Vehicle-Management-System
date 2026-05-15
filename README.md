# Vehicle Management System

This repository contains a practical MVP for the proposal you shared:

- `backend/`: FastAPI API with PostgreSQL/PostGIS-ready models, JWT auth, task management, trip lifecycle, GPS logging, deviation flags, and reporting endpoints.
- `web/`: React + Vite admin dashboard for login, dashboard metrics, map view, task assignment, trip monitoring, and reports.
- `mobile/`: Flutter driver app for login, assigned tasks, trip lifecycle actions, GPS queueing, and trip history.
- `docker-compose.yml`: PostGIS database and optional OSRM placeholder service.

## Proposal review

Your proposal is strong and already covers the right system boundaries. I adjusted a few things in the implementation to make it buildable as an MVP:

- `users` and `drivers` are both kept. `users` handles auth and roles, while `drivers` stores driver-specific profile data.
- Geofence validation is implemented at arrival time using stored geofence coordinates and radius.
- Route deviation is implemented as a mileage/deviation check now, with an OSRM route fetch hook already in place for estimated distance and future richer comparisons.
- Real-time sockets, Celery/RQ, and production-grade security hardening are left as next-phase upgrades.

## Seed accounts

- Admin: `admin@vms.local` / `Admin123!`
- Driver: `driver@vms.local` / `Driver123!`

## Backend setup

1. Start PostGIS:

```bash
docker compose up -d postgres
```

2. Create a Python virtual environment and install dependencies:

```bash
cd backend
python -m venv venv
venv\Scripts\activate
pip install -r requirements.txt
copy .env.example .env
```

3. Apply database migrations:

```bash
alembic upgrade head
```

Migration revision IDs must stay at or below 32 characters so they fit Alembic's default `alembic_version.version_num` column. The backend test suite includes a migration-chain guard for this.

If you already have an existing local database that was created before Alembic was added, stamp it first and then apply later revisions:

```bash
alembic stamp 0001_initial_schema
alembic upgrade head
```

4. Run the API:

```bash
uvicorn app.main:app --host 0.0.0.0 --reload --port 8000
```

Use `--host 0.0.0.0` for real phone testing so devices on the same Wi-Fi can reach the API. If Windows Firewall prompts for Python, allow private-network access.

For staging/production-style environments, set these before startup:

- `ENVIRONMENT=staging` or `ENVIRONMENT=production`
- a real `SECRET_KEY`
- `SEED_DATA_ON_STARTUP=false`
- `ALLOW_PUBLIC_REGISTRATION=false`

Seed data is intentionally development-only. Production and staging settings reject startup seed data so demo users and default passwords cannot be created accidentally.

## Web setup

```bash
cd web
copy .env.example .env
npm install
npm run dev
```

## OSRM road routing setup

The map polyline follows roads only when OSRM is running with prepared map data. From the repository root:

```powershell
.\scripts\setup-osrm-myanmar.ps1
```

This downloads the Myanmar OpenStreetMap extract, prepares OSRM files under `infra/osrm`, starts the optional OSRM service, and tests `http://localhost:5000`.
The script tries Geofabrik first, then BBBike if Geofabrik is unreachable.
The local Docker setup uses OSRM CH mode for a static road network, which is more reliable for this Windows development setup than the multi-step MLD preparation path.
If the download was interrupted or OSRM reports `PBF error: truncated data`, run:

```powershell
.\scripts\setup-osrm-myanmar.ps1 -ForceDownload
```

If both automatic sources are blocked by your network, download one of these files in a browser and save it as `infra/osrm/region.osm.pbf`:

- `https://download.geofabrik.de/asia/myanmar-latest.osm.pbf`
- `https://download3.bbbike.org/osm/pbf/region/asia/myanmar.osm.pbf`

To check OSRM later:

```powershell
cd "C:\Users\user\Desktop\Vehicle Management"
docker compose --profile optional ps osrm
curl "http://localhost:5000/route/v1/driving/96.1951,16.8661;96.1470,16.9980?overview=false"
```

The response should include `"code":"Ok"`. If the backend runs locally, keep `OSRM_BASE_URL=http://localhost:5000` in `backend/.env`. If the backend runs inside Compose, `docker-compose.yml` already uses `OSRM_BASE_URL=http://osrm:5000`.

## Mobile setup

This Flutter app is provided as source code first. If you want full Android/iOS runner folders, run Flutter project bootstrap in the `mobile/` directory:

```bash
cd mobile
flutter create .
flutter pub get
flutter run --dart-define=API_BASE_URL=http://10.0.2.2:8000
```

Use `http://10.0.2.2:8000` for an Android emulator. Use your computer LAN IP for a real phone, for example `http://10.10.1.41:8000` when the backend is running on this machine. API endpoints are build-time configuration and must not be exposed on the normal user login screen.

## Key API routes

New production clients should use `/api/v1/...`. Existing clients can keep using `/api/...` during migration.

- `POST /api/auth/login`
- `POST /api/v1/auth/login`
- `GET /api/auth/me`
- `GET /api/v1/auth/me`
- `GET /api/lookups/vehicles`
- `GET /api/lookups/drivers`
- `GET /api/lookups/geofences`
- `GET /api/tasks`
- `POST /api/tasks`
- `GET /api/trips`
- `POST /api/trips/{trip_id}/start`
- `POST /api/trips/{trip_id}/arrive`
- `POST /api/trips/{trip_id}/complete`
- `POST /api/trips/{trip_id}/gps`
- `GET /api/reports/dashboard`
- `GET /api/reports/driver-performance`
- `GET /api/reports/mileage`
- `GET /api/v1/ops/ready`
- `GET /api/v1/ops/metrics`

## Backend tests

```bash
cd backend
pytest
```

## Recommended next steps

- Harden authentication and user lifecycle controls for production.
- Add background jobs for report exports and alert processing.
- Upgrade GPS deviation logic from mileage-only to full path-vs-route analysis.
- Add WebSocket live tracking and push updates to the admin map.

## Production architecture direction

The production target adds Redis, Celery workers, WebSocket live updates, Nginx, and Dockerized services around the existing Flutter, React, FastAPI, and PostgreSQL stack.

See [docs/architecture/production-architecture.md](docs/architecture/production-architecture.md) for runtime topology and backend layer boundaries.

For the free cloud production setup from the deployment PDF, see [docs/deployment/free-cloud-production.md](docs/deployment/free-cloud-production.md). It covers Vercel, Render, Supabase, Cloudinary, Cloudflare, and UptimeRobot settings.
