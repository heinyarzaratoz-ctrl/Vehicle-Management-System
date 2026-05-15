# Production Architecture

This document defines the first production-level target architecture for the Vehicle Management System.

## Runtime Topology

```text
Flutter Driver App
React Admin Web
        |
        v
Nginx Reverse Proxy
        |
        v
FastAPI Backend
  - REST API
  - WebSocket Gateway
  - Auth and RBAC
  - Business Services
  - Integration Services
        |
        +--> PostgreSQL + PostGIS
        +--> Redis
        +--> Celery Workers
        +--> Celery Beat Scheduler
```

## Core Responsibilities

### Flutter Driver App

- Driver authentication.
- Assigned task and trip lifecycle actions.
- GPS capture and offline queueing.
- Push notification registration.

### React Admin Web

- Dispatching and master data management.
- Live trip monitoring.
- Reports and operational dashboards.
- Enterprise admin workflows.

### Nginx

- TLS termination in production.
- Reverse proxy for REST and websocket traffic.
- Static React asset serving.
- Request size and timeout controls.

### FastAPI Backend

- Public API gateway for web and mobile clients.
- Business workflow orchestration.
- REST endpoints for CRUD and reporting.
- WebSocket gateway for live tracking events.
- Integration boundary for Odoo, SAP, FCM, OSRM, and future systems.

### PostgreSQL + PostGIS

- Source of truth for users, vehicles, drivers, trips, tasks, geofences, GPS history, audit flags, and integration state.
- Spatial queries and geofence data.
- Long-term auditable records.

### Redis

- Celery broker and result backend.
- Short-lived cache.
- Live-tracking coordination.
- Future rate limiting and distributed locks.

### Celery Workers

- Report generation.
- Notification delivery.
- ERP synchronization.
- Retryable integration jobs.
- Scheduled maintenance tasks through Celery Beat.

## Backend Layer Boundaries

### API Layer

FastAPI routers should validate request shape, enforce authentication dependencies, and delegate to services. Routers should not own business workflows.

### Service Layer

Services own business rules, transaction boundaries, lifecycle state machines, and audit behavior. Task assignment, trip lifecycle, and integration orchestration belong here.

### Repository Layer

Repositories should encapsulate database access, locking, reusable queries, and tenant scoping. Complex queries and concurrency controls should live here as the system grows.

### Integration Layer

Integration clients and mappers should isolate external contracts for Odoo, SAP, FCM, OSRM, and other systems. Field ownership, units, enum mapping, retries, and idempotency must be documented.

### Worker Layer

Celery tasks should be idempotent and retry-aware. Workers should call service-layer functions instead of duplicating business rules.

Notification delivery now goes through `app.services.notifications.dispatch_push_to_user`. Development can use inline delivery; production should set `NOTIFICATION_DELIVERY_MODE=celery` so push delivery is retried by workers.

### WebSocket Layer

WebSocket handlers should authenticate clients, manage subscriptions, and push best-effort events. Clients must refetch canonical REST data after reconnect.

### Cache Layer

Cache logic should be explicit about TTL, invalidation, tenant isolation, and stale-data tolerance. PostgreSQL remains the source of truth.

## First Production Milestones

1. Move trip lifecycle into a strict state machine with broader tests.
2. Add repository layer for locking and complex queries.
3. Add integration outbox tables for Odoo/SAP sync.
4. Publish GPS updates through Redis-backed websocket fanout.
5. Move report exports to Celery.
6. Expand metrics beyond uptime into request counts, job failures, and notification outcomes.
7. Remove tracked generated files, local environments, and secrets from Git.
