# Code Commenting Standard

This standard applies to the Vehicle Management System across the FastAPI backend, PostgreSQL database layer, React web frontend, Flutter mobile app, background workers, websocket flows, cache logic, and future Odoo/SAP integrations.

The goal is not more comments. The goal is better comments: comments that preserve business intent, integration contracts, operational risk, and architectural reasoning.

## Core Principle

Comment the why, the business constraint, the operational risk, or the external contract.

Do not comment the obvious what when the code already communicates it through naming, types, structure, and tests.

## Required Comments

### Business Rules

Required when code enforces domain behavior that is not obvious from syntax.

Compliant:

```python
# Drivers cannot complete a trip before all assigned stops are arrived.
# ERP billing depends on final stop completion timestamps.
if trip.has_pending_stops:
    raise TripCompletionError(...)
```

Use for trip lifecycle rules, driver eligibility, vehicle assignment, geofence validation, mileage policy, tenant boundaries, and audit behavior.

### Architectural Decisions

Required when code uses a design choice that could look unusual without context.

Compliant:

```python
# Keep lifecycle transitions in the service layer so web, mobile,
# background jobs, and ERP syncs share one state machine.
```

Large decisions should be captured in an ADR and linked from the comment when useful.

### Transaction Boundaries

Required around multi-step writes that must succeed or fail together.

Compliant:

```python
# Transaction boundary: task, trip, stops, and audit event must commit together.
# A partial assignment would leave the driver app with an unusable trip.
with db.begin():
    create_task(...)
    create_trip(...)
    create_stops(...)
    write_audit_event(...)
```

### Integration Mappings

Required for Odoo, SAP, Firebase/FCM, maps, GPS providers, payment systems, and other external APIs.

Compliant:

```python
# SAP mapping: VMS vehicle.license_plate maps to SAP Equipment.ExternalID.
# Do not use vehicle.id because SAP requires stable business identifiers.
sap_payload["ExternalID"] = vehicle.license_plate
```

Document field ownership, units, timezone assumptions, enum translation, external IDs, idempotency keys, and API version assumptions.

### Retry Logic

Required when retry behavior affects external systems or user-visible state.

Compliant:

```python
# Retry only transport failures. Business validation errors from SAP are final
# and must remain visible for operations review.
```

Document retryable conditions, non-retryable conditions, backoff, max attempts, idempotency protection, and dead-letter behavior.

### Caching Rules

Required when cached data affects correctness or operational visibility.

Compliant:

```python
# Cache vehicle availability for 30 seconds only.
# Longer TTL can assign vehicles that were just reserved by another dispatcher.
```

Document TTL, invalidation triggers, tenant scoping, stale-data tolerance, and fallback behavior.

### Websocket Event Rules

Required for event ordering, payload contracts, and delivery guarantees.

Compliant:

```python
# Emit trip.started after commit so subscribers never receive an event
# for a trip state that is later rolled back.
```

Document event name, payload contract, ordering guarantee, delivery semantics, reconnect behavior, and authorization filtering.

### Concurrency Controls

Required where race conditions are possible.

Compliant:

```python
# Row lock prevents two dispatchers from assigning the same vehicle
# to overlapping active trips.
vehicle = repo.lock_vehicle_for_assignment(vehicle_id)
```

Use for row locks, optimistic locking, version columns, distributed locks, idempotency keys, and worker deduplication.

### Technical Debt Markers

Allowed only when specific, owned, and traceable.

Compliant:

```python
# TODO(VMS-421, owner: platform): Replace mileage-only deviation detection
# with route polyline comparison. Current logic misses short detours.
```

Non-compliant:

```python
# TODO: fix later
```

## Avoid Comments For

Avoid comments that merely restate simple code.

Non-compliant:

```python
# Get user by email
user = db.query(User).filter(User.email == email).first()
```

Non-compliant:

```tsx
// Set loading to true
setLoading(true);
```

Non-compliant:

```dart
// Loop through trips
for (final trip in trips) {
```

Prefer expressive names:

```python
assigned_driver = driver_repository.get_active_driver(driver_id)
```

## Layer-Specific Rules

### API Layer

Routers should be thin. Comment only request normalization, auth boundaries, compatibility behavior, and versioning decisions.

Compliant:

```python
# Mobile clients still send "username" for historical reasons.
# Treat it as email until v2 auth payloads are released.
```

Avoid comments for simple service delegation.

### Service Layer

The service layer is the primary home for business-rule comments and workflow docstrings.

Required for task assignment, trip lifecycle, geofence validation, audit generation, ERP sync orchestration, and enterprise tenant rules.

Compliant:

```python
def complete_trip(trip_id: int, payload: TripCompletionRequest) -> Trip:
    """
    Completes a driver trip after validating stop completion, odometer policy,
    geofence state, and audit requirements.

    Called by mobile API and future ERP-triggered workflows.
    """
```

### Repository Layer

Repositories should mostly rely on clear method names. Comment complex query intent, locking behavior, index assumptions, and tenant scoping.

Compliant:

```python
# Uses SELECT FOR UPDATE to serialize active vehicle assignment decisions.
# Without this, concurrent dispatchers can reserve the same vehicle.
```

### Integration Layer

Integration clients and mappers must document external contracts.

Required comments include field mappings, enum mappings, units, timezone conversion, source-of-truth ownership, retry policy, and idempotency.

Compliant:

```python
# Odoo expects distance in kilometers with two decimals.
# VMS stores float kilometers from GPS and odometer calculations.
payload["x_actual_distance_km"] = round(trip.actual_distance_km, 2)
```

### Background Workers

Workers must document idempotency, retries, scheduling assumptions, partial failures, and dead-letter behavior.

Compliant:

```python
# Idempotency key is trip_id + event_type so worker retries do not create
# duplicate ERP shipment confirmations.
```

### Websocket Handlers

Websocket handlers must document delivery semantics and recovery behavior.

Compliant:

```python
# Trip location events are best-effort. Clients must fetch /trips/{id}
# after reconnect to recover missed positions.
```

### Cache Logic

Cache logic must document TTL, invalidation, stale-data risk, tenant isolation, and fallback behavior.

Compliant:

```python
# Cache geofence lookup per tenant because geofences rarely change,
# but invalidate immediately after admin edits.
```

## Inline Comments, Docstrings, And Naming

Use docstrings for public service methods, integration clients, repositories, background jobs, and shared utilities.

Use inline comments for local logic where the next few lines need business, operational, or integration context.

Use expressive naming instead of comments for simple assignments, loops, conditions, and transformations.

Compliant inline comment:

```python
# Persist audit flag before raising so failed geofence attempts remain reviewable.
self.audit_repo.create_geofence_miss(...)
raise OutsideGeofenceError(...)
```

Prefer naming:

```python
is_driver_assigned_to_trip = trip.driver_id == current_driver.id
```

over:

```python
# Check if driver owns trip
owns_trip = trip.driver_id == current_driver.id
```

## TODO Standard

All TODOs must use:

```text
TODO(VMS-123, owner: team): Action-oriented summary.
```

Every TODO must include a ticket/reference, owner, reason, and risk when the risk is not obvious.

Compliant:

```python
# TODO(VMS-812, owner: integrations): Move SAP sync to outbox pattern.
# Current direct-call approach can lose events if SAP times out after DB commit.
```

Non-compliant:

```python
# TODO: improve SAP
```

## Enforcement

- PR reviewers must reject vague TODOs and obvious comments.
- Run `scripts/check-todo-comments.ps1` before review.
- Large design choices should use ADRs and comments should link to the ADR when needed.
- Integration mappers must document field ownership, units, timezone handling, and enum translation.
- Service-layer critical workflows must have docstrings.
- Comments must be updated in the same PR as behavior changes.
- Misleading comments are treated as bugs.

## Enterprise Principles

1. Comments preserve business intent.
2. Comments explain risk, not syntax.
3. Integration comments are part of the external contract.
4. Transaction, retry, cache, websocket, and concurrency behavior must be documented near the code.
5. TODOs must be actionable, owned, and traceable.
6. Prefer clear names and small functions before adding comments.
7. A stale comment is worse than no comment.

