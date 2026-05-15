# Alembic Migration Plan

## Current status

Alembic is now the required schema path for the backend. Startup does not create or alter schema objects.

Hardening rules now in place:
- migration revision IDs must be 32 characters or shorter
- the migration chain must have one root and one head
- `SEED_DATA_ON_STARTUP=false` disables seed execution at the seed function boundary
- production and staging reject seed data on startup through settings validation
- generated folders, local virtual environments, local `.env` files, and service-account secrets are ignored by `.gitignore`

This plan converts the current backend from runtime schema mutation to a controlled migration workflow.

Current problem:
- schema creation and backfill logic live in app startup
- release safety depends on `create_all()` and inline `ALTER TABLE`
- rollback and multi-environment promotion are not controlled

Target state:
- schema changes are managed only through Alembic revisions
- app startup performs no DDL or backfill work
- every environment upgrades through explicit migration steps

## Scope

This plan covers:
- Alembic initialization
- baseline migration strategy
- extraction of startup SQL from `app/main.py`
- backfill migration design
- rollout order for local, test, and future production environments

This plan does not yet cover:
- integration events
- worker queue migrations
- ERP schema mapping

## Current schema-changing startup logic

File:
[main.py](C:\Users\user\Desktop\Vehicle Management\backend\app\main.py)

Current startup responsibilities that must move to Alembic:
- `Base.metadata.create_all(bind=engine)`
- `ALTER TABLE geofences ... township`
- `ALTER TABLE geofences ... address`
- `ALTER TABLE geofences ... is_active`
- `ALTER TABLE vehicles ... vehicle_category`
- `ALTER TABLE vehicles ... fuel_type`
- `ALTER TABLE vehicles ... brand`
- `ALTER TABLE vehicles ... manufacture_year`
- `ALTER TABLE vehicles ... color`
- `ALTER TABLE tasks ... origin_address`
- `ALTER TABLE tasks ... destination_address`
- `ALTER TABLE task_stops ... address`
- `ALTER TABLE trips ... current_stop_order`
- `ALTER TABLE trips ... total_stops`
- task stop backfill insert
- trip `total_stops` backfill update

After Alembic is in place, startup should be reduced to:
- middleware setup
- router registration
- optional seed/bootstrap logic only if intentionally environment-scoped

## Delivery order

We should execute the migration work in this order:

1. Add Alembic scaffolding
2. Create a baseline revision for the current desired schema
3. Create data migration revisions for startup backfill logic
4. Remove runtime DDL from startup
5. Validate local upgrade from empty DB
6. Validate upgrade from existing DB
7. Document team workflow

## Step 1: Add Alembic scaffolding

Create these backend files and folders:

```text
backend/
  alembic.ini
  alembic/
    env.py
    script.py.mako
    versions/
```

Key implementation notes:
- use SQLAlchemy metadata from [entities.py](C:\Users\user\Desktop\Vehicle Management\backend\app\models\entities.py)
- load database URL from [config.py](C:\Users\user\Desktop\Vehicle Management\backend\app\core\config.py)
- keep Alembic environment independent from FastAPI startup

Files to reference:
- [session.py](C:\Users\user\Desktop\Vehicle Management\backend\app\db\session.py)
- [base.py](C:\Users\user\Desktop\Vehicle Management\backend\app\db\base.py)
- [entities.py](C:\Users\user\Desktop\Vehicle Management\backend\app\models\entities.py)

## Step 2: Define baseline migration strategy

We should treat the current model set in [entities.py](C:\Users\user\Desktop\Vehicle Management\backend\app\models\entities.py) as the target schema baseline.

Recommended baseline approach:
- create one initial Alembic revision that creates the current tables and indexes
- include:
  - users
  - drivers
  - vehicles
  - geofences
  - tasks
  - trips
  - task_stops
  - gps_logs
  - audit_flags
  - maintenance_logs
  - user_device_tokens
- include spatial indexes and geography columns

Important decision:
- do not import old startup SQL into the baseline migration
- the baseline should create the final desired schema, not replay historical drift

## Step 3: Add data backfill migration(s)

The startup routine currently performs data repair/backfill, which should become explicit data migrations.

Recommended split:

### Revision A: structural baseline
Purpose:
- create all current tables/columns/indexes

### Revision B: task stop backfill
Purpose:
- for legacy tasks without `task_stops`, create one stop from destination fields

Logic source:
[main.py](C:\Users\user\Desktop\Vehicle Management\backend\app\main.py)

### Revision C: trip total stop backfill
Purpose:
- update `trips.total_stops` from actual `task_stops` counts

Logic source:
[main.py](C:\Users\user\Desktop\Vehicle Management\backend\app\main.py)

Reason for separate revisions:
- easier testing
- easier rollback reasoning
- clearer data-migration audit trail

## Step 4: Remove runtime DDL from startup

After the baseline and backfill migrations are verified, simplify:

File:
[main.py](C:\Users\user\Desktop\Vehicle Management\backend\app\main.py)

Changes to make:
- remove `Base.metadata.create_all(bind=engine)`
- remove all `ALTER TABLE` calls
- remove task stop and trip backfill SQL

Keep only:
- app setup
- optional seed logic if it remains intentional for non-production environments

Recommended follow-up:
- make seeding environment-controlled, not unconditional
- production should not auto-seed admin/demo records

Related file:
[seed.py](C:\Users\user\Desktop\Vehicle Management\backend\app\seed.py)

## Step 5: Local validation scenarios

We should validate two paths.

### Scenario 1: Empty database
Goal:
- a new database can be upgraded from zero to current schema using Alembic only

Validate:
- all tables exist
- PostGIS-dependent structures still work
- backend starts without running DDL

### Scenario 2: Existing database
Goal:
- an already used local database upgrades cleanly

Validate:
- no loss of current data
- existing tasks receive task stop backfill correctly
- existing trips receive correct `total_stops`

## Step 6: Team workflow after migration adoption

After this refactor, the team workflow should become:

1. change SQLAlchemy models
2. generate or hand-write Alembic revision
3. review migration
4. run local upgrade
5. test application behavior
6. deploy migration before or with app release

No schema-changing code should be added to:
- startup hooks
- routers
- seed scripts
- runtime service methods

## Step 7: Documentation updates

Update:
- [README.md](C:\Users\user\Desktop\Vehicle Management\README.md)

Add:
- how to run migrations
- how to create revisions
- when to write data migrations
- rollout order for backend deploys

Recommended backend commands section:

```text
alembic upgrade head
alembic revision --autogenerate -m "describe change"
alembic downgrade -1
```

## Concrete task backlog

### Task 1
Create Alembic scaffolding.

Outputs:
- `backend/alembic.ini`
- `backend/alembic/env.py`
- `backend/alembic/versions/`

### Task 2
Wire Alembic metadata to SQLAlchemy models.

Outputs:
- `env.py` imports current metadata from backend models/base

### Task 3
Create initial schema revision.

Outputs:
- first revision file in `alembic/versions/`

### Task 4
Create data backfill revision for `task_stops`.

Outputs:
- second revision file

### Task 5
Create data backfill revision for `trips.total_stops`.

Outputs:
- third revision file

### Task 6
Remove runtime schema mutation from [main.py](C:\Users\user\Desktop\Vehicle Management\backend\app\main.py).

Outputs:
- simplified startup

### Task 7
Gate or refactor seed behavior for non-production use.

Outputs:
- environment-aware seeding decision

### Task 8
Update README migration instructions.

Outputs:
- migration workflow documented

## Risks during implementation

### Risk 1: Existing DB drift
Some developer databases may already differ from the models.

Mitigation:
- inspect current schema before stamping or upgrading
- use explicit backfill revisions instead of relying on autogenerate alone

### Risk 2: Spatial/PostGIS types
Alembic autogenerate may need manual review for geography columns and indexes.

Mitigation:
- hand-review baseline migration around:
  - `Geography`
  - GIST indexes

### Risk 3: Seed collisions
Seed logic may conflict with migration timing or existing data.

Mitigation:
- seed only after migration success
- avoid production auto-seeding

## Recommended acceptance criteria

Phase 1 migration work is complete when:
- backend startup contains no schema-altering SQL
- a fresh DB can be created with `alembic upgrade head`
- an existing DB upgrades cleanly without data loss
- current task/trip behavior still works after migration adoption
- migration workflow is documented for the team

## What I recommend we implement next

The next execution step should be:

1. add Alembic scaffolding
2. create the baseline revision
3. create the two backfill revisions
4. remove startup DDL from [main.py](C:\Users\user\Desktop\Vehicle Management\backend\app\main.py)

That is the safest entry into the broader architecture stabilization roadmap.
