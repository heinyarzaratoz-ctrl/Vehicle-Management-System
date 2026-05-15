# Vehicle Management System - Functionality Review

Review date: 2026-05-14  
Scope: FastAPI backend, PostgreSQL/PostGIS database, React admin web app, Flutter mobile app, Redis/Celery/WebSocket support, OSRM road routing, deployment and engineering documentation.

## 1. Executive Summary

The project is now beyond a simple MVP. It already supports the main business flow for a Vehicle Management System:

1. Admin manages users, vehicles, drivers, and geofences.
2. Requestor submits vehicle request forms from mobile.
3. Admin reviews pending requests and can arrange one or more requests into a single driver task.
4. Driver receives assigned tasks on mobile, starts the trip, records intermediate stop arrivals, and completes the trip with final odometer and mandatory attachment.
5. Backend stores GPS pings, publishes live location events, calculates distance and deviation, and updates trip status.
6. Admin monitors trips, route progress, planned route, GPS trail, and reports from the web dashboard.

Production readiness is partially implemented. Security, deployment configuration, upload limits, migration tests, health checks, and clean architecture docs exist. The system still needs more work for enterprise scale, especially ERP integration, full automated testing coverage, robust background job workflows, audit review screens, and production-grade observability.

## 2. Technology Stack

| Area | Technology | Current Purpose |
| --- | --- | --- |
| Backend | FastAPI | REST API, auth, business workflows, trip lifecycle |
| Database | PostgreSQL + PostGIS | Relational data, geofence points, GPS points |
| Web | React + Vite | Admin dashboard and operations console |
| Mobile | Flutter | Driver and requestor mobile workflows |
| Cache / Messaging | Redis | GPS event relay and optional worker support |
| Background Jobs | Celery | Optional push notification delivery mode |
| Real Time | WebSocket | Admin-only live trip tracking |
| Routing | OSRM | Road-following route polyline, estimated distance and time |
| Deployment | Docker, Nginx, Render/Vercel/Supabase docs | Local and cloud deployment direction |
| Storage | Local or Cloudinary | Trip and request attachments |

System timezone configuration is set to `Asia/Yangon` in the backend settings. Web and mobile clients display server timestamps in local device time.

## 3. User Roles

### Admin

Admin users operate from the React web app. They can:

- Log in to the admin console.
- Manage users and roles.
- Manage vehicle master data.
- Manage driver records.
- Manage geofence records.
- Create direct driver tasks.
- Review requestor vehicle requests.
- Arrange one request or multiple requests into a shared driver task.
- Monitor trips and live GPS locations.
- View dashboard metrics and reports.

### Driver

Driver users operate from the Flutter mobile app. They can:

- Log in with assigned credentials.
- View assigned and in-progress tasks.
- Start a trip.
- View a trip map after start.
- Record arrival at intermediate stops only.
- Complete a trip at the final destination.
- Enter final odometer reading.
- Upload mandatory completion attachment up to 50 MB.
- View completed trip history.
- Receive assignment and reminder notifications.
- Upload GPS locations every 5 seconds during live tracking.

### Requestor

Requestor users operate from the Flutter mobile app. They can:

- Log in with assigned credentials.
- View dashboard summary.
- Submit a vehicle request form.
- Attach a file up to 50 MB.
- View pending requests.
- View active assigned vehicle/driver information.
- View completed or rejected request history.

## 4. Main Business Workflows

### 4.1 Admin Direct Task Assignment

Admin creates a task from the web Tasks page.

Flow:

1. Admin enters title, description, start point, stop points, ending point, schedule, vehicle, and driver.
2. Backend validates active vehicle and active driver.
3. Backend calculates estimated distance and route polyline with OSRM when available.
4. Backend creates a task with status `assigned`.
5. Backend creates a linked trip with status `not_started`.
6. Backend sends push notification to the assigned driver.
7. Driver sees the task in the mobile Tasks list.

Important rule:

- Tasks can only be edited or deleted before the linked trip starts.

### 4.2 Requestor Vehicle Request

Requestor submits a request from the mobile Request tab.

Captured fields:

- Requester name, read-only from logged-in user
- Employee ID, read-only from logged-in user
- Department, read from the logged-in user's profile
- Number of passengers
- Departure date and time
- Arrival date and time
- Requested vehicle type
- Remark
- Attachment
- Starting point
- Stop points
- Ending point

Current behavior:

- Request form is saved as a `vehicle_requests` record.
- Request status starts as `pending`.
- Requestor sees pending requests in the Request tab.
- Requestor sees assigned request information on the Dashboard active assignment card.
- Requestor sees completed or rejected requests in History.

### 4.3 Admin Request Arrangement

Admin reviews submitted requests from the web Requests page.

Current behavior:

- Only pending requests are shown in the main request list.
- Admin can click one request to arrange it individually.
- Admin can select two or more requests and use one `Arrange selected` action.
- The page transitions into a dedicated task form view.
- Admin maps request routes into task stops and ending point.
- Admin selects vehicle and driver.
- Backend creates one driver task for the selected requests.
- Selected requests become `assigned` and are linked to the created task.
- Processed requests no longer appear in the pending request list.
- Requestors receive assigned vehicle and driver details.

Business value:

- Supports pooling multiple requestors into one vehicle when routes are similar or nearby.

### 4.4 Driver Trip Lifecycle

Driver operates assigned trips from mobile.

Flow:

1. Driver opens assigned task.
2. Driver taps `Accept & Start`.
3. Backend marks trip as `started` and task as `in_progress`.
4. Mobile starts foreground GPS tracking.
5. Mobile uploads GPS every 5 seconds.
6. Driver can tap `Arrival` for any intermediate stop, regardless of assigned order.
7. Backend verifies driver is within the allowed stop radius.
8. Backend stores the actual arrival order.
9. Driver completes trip at final destination.
10. Driver enters final odometer.
11. Driver uploads mandatory completion attachment.
12. Backend marks trip and task as completed.
13. Backend calculates Actual KM from final odometer minus vehicle current KM.
14. Backend updates vehicle current KM to the final odometer.

Important rules:

- Arrival is allowed only for intermediate stops.
- Arrival is not allowed for start point or final destination.
- Driver must be inside the stop radius to record arrival.
- If outside radius, backend returns: `You are out of area.`
- Odometer is required only at final completion.
- Completion attachment is mandatory.
- Attachment size limit is 50 MB.
- Final odometer cannot be lower than the vehicle current KM.

### 4.5 Live Tracking

Live tracking is intended for admin users only.

Flow:

1. Driver starts a trip.
2. Mobile uploads GPS every 5 seconds.
3. FastAPI saves GPS logs.
4. Redis publishes trip location events.
5. WebSocket sends location events to the admin web trip detail page.
6. React map updates the latest driver location and GPS trail.

Access control:

- WebSocket trip tracking requires a valid token.
- Only admin users can open live trip tracking sockets.

### 4.6 Route Planning

The system supports road-following route planning through OSRM.

Current behavior:

- Admin defines start, waypoint stops, and end.
- Backend calls OSRM for each route segment.
- Backend stores route polyline, estimated distance, and estimated time.
- Web Trip Detail shows planned route and GPS trail.
- Mobile Trip Detail shows the road route after trip start if OSRM route data exists.

Fallback behavior:

- If OSRM is unavailable, backend can still estimate distance using straight-line Haversine distance.
- Mobile does not draw a fake straight line for the route; it shows a message that OSRM is required for road-following route display.

## 5. Web Admin Functionality

### Dashboard

Shows:

- Active trips
- Pending tasks
- Total vehicles
- Open alerts
- Assigned destination map
- Current trip lifecycle table
- Recent task assignments

### Users

Supports:

- User list
- Search
- Create user
- Edit user
- Activate / deactivate user
- Delete user when safe
- Unique employee ID
- Roles: admin, driver, requestor
- Driver profile mapping when role is driver

Protections:

- Admin cannot deactivate or demote their own admin account.
- User cannot be deleted when referenced by requests or assigned driver tasks.

### Vehicles

Supports:

- Vehicle list
- Search
- Create vehicle
- Edit vehicle
- Activate / deactivate vehicle
- Delete vehicle when safe
- Vehicle ownership
- Vehicle category
- Plate number
- Brand, model, fuel, year, color
- Current odometer / current KM

Important rule:

- Vehicle current KM is updated when a trip is completed.

### Drivers

Supports:

- Driver list
- Search
- Create driver
- Edit driver
- Activate / deactivate driver
- Delete driver when safe
- Driver type
- Phone number
- License number

Note:

- The Drivers form intentionally does not expose email or password. Driver login is managed through the user access model.

### Geofences

Supports:

- Geofence list
- Create, edit, activate, deactivate, delete
- Name, coordinates, township, address, radius
- Township auto-detection helper
- Radius used for stop arrival validation

### Tasks

Supports:

- List tasks
- Search tasks
- Create direct task
- Edit task before trip starts
- Delete task before trip starts
- Multiple stop points
- Ending point
- Vehicle and driver assignment
- Scheduled date/time
- Estimated distance

### Vehicle Requests

Supports:

- Pending request list
- Multi-select requests
- Arrange multiple requests into one task
- Click one request to arrange individually
- Dedicated form view for arrangement
- Admin note
- Processed requests removed from pending list

### Trips

Supports:

- Trip monitor list
- Status
- Scheduled date
- Vehicle plate
- Driver name
- Actual KM
- Verified KM
- Deviation percent
- Click-through to trip detail

### Trip Detail

Shows:

- Task title
- Driver
- Vehicle
- Trip status
- Stop progress
- Planned distance
- Estimated time
- Actual KM
- Last GPS ping
- Planned route polyline
- GPS trail
- Latest driver marker
- Stop completion table

### Reports

Current reports:

- Driver performance
- Completed trip count
- Average deviation
- Mileage report
- Verified distance export view

## 6. Mobile Functionality

### Shared Mobile Behavior

- Login screen hides the API base URL from users.
- Location permission is required before the app opens.
- Profile sheet allows sign out.
- Push notifications can show alerts and refresh relevant data.
- API base URL is configured at build time.
- Reminder notifications are synchronized while the app is active.

### Driver Dashboard

Shows:

- Task count
- Open trip count
- Completed trip count
- Simple workflow guidance
- Refresh action

### Driver Tasks

Shows only:

- Assigned tasks
- In-progress tasks

Does not show:

- Completed trips

### Driver Task Detail

Supports:

- Start trip
- Show trip map after start
- Show road route polyline when OSRM route exists
- Show current driver marker
- Show estimated distance and time
- Show route stops
- Record arrival for intermediate stops
- Complete trip with final odometer and mandatory attachment

### Driver History

Shows only completed trips.

Includes:

- Route
- Scheduled time
- Stop progress
- Actual distance
- Verified distance
- Final odometer
- Attachment name and size
- Deviation percent
- Started and completed timestamps

### Requestor Dashboard

Shows:

- Active assigned vehicle cards for `assigned` and `in_progress` task statuses only
- Assigned vehicle name and plate
- Driver name and phone
- Trip status
- Departure time
- One-click assignment detail view

Completed trips are automatically excluded from the active dashboard list and appear in History instead.

### Requestor Request Tab

Shows:

- Pending requests
- Plus button for new request
- New request form

### Requestor History Tab

Shows:

- Completed assigned trips
- Rejected requests

Does not show:

- Pending requests
- In-progress assigned trips

## 7. Backend API Summary

New clients should use `/api/v1/...`. Existing clients currently also use `/api/...`.

| Area | Main Routes |
| --- | --- |
| Auth | `POST /api/v1/auth/login`, `GET /api/v1/auth/me`, `POST /api/v1/auth/device-token` |
| Users | `/api/v1/master/users` |
| Vehicles | `/api/v1/master/vehicles` |
| Drivers | `/api/v1/master/drivers` |
| Geofences | `/api/v1/master/geofences` |
| Lookups | `/api/v1/lookups/vehicles`, `/drivers`, `/geofences` |
| Tasks | `GET/POST /api/v1/tasks`, `PUT/DELETE /api/v1/tasks/{id}` |
| Trips | `GET /api/v1/trips`, `GET /api/v1/trips/{id}` |
| Trip lifecycle | `POST /start`, `/stops/{stop_id}/arrive`, `/complete-submission`, `/gps` |
| Requests | `GET/POST /api/v1/vehicle-requests`, `/form`, `/assign`, `/assign-task`, `/reject` |
| Reports | `/api/v1/reports/dashboard`, `/driver-performance`, `/mileage` |
| Observability | `/api/v1/ops/ready`, `/api/v1/ops/metrics` |
| WebSocket | `/ws/trips/{trip_id}?token=...` |

## 8. Data Model Summary

Main tables:

- `users`: login identity, employee ID, role, active status
- `drivers`: driver profile linked to a user
- `vehicles`: vehicle master data and current KM
- `geofences`: named coordinates, township, address, radius
- `tasks`: admin-created driver assignment
- `task_stops`: ordered route stops and actual arrival order
- `trips`: lifecycle record linked one-to-one with a task
- `gps_logs`: live GPS pings
- `audit_flags`: deviation and geofence miss flags
- `vehicle_requests`: requestor-submitted vehicle request forms
- `user_device_tokens`: Firebase push notification tokens
- `maintenance_logs`: table exists, but full maintenance workflow is not yet built in UI

## 9. Security and Access Control

Implemented:

- JWT authentication
- Password hashing
- Role-based access rules
- Admin-only master data and reports
- Driver-only assigned trip access
- Requestor-only request creation
- Admin-only trip WebSocket access
- Public registration disabled by default
- Production config rejects weak defaults
- Rate limiting hooks for auth and default APIs
- Device tokens deactivated when users/drivers are deactivated
- Upload validation for extension and size

Needs more work for enterprise:

- Refresh tokens and token revocation
- Password reset and account lockout workflow
- Audit log screen for admin actions
- Granular permissions beyond admin/driver/requestor
- HTTPS-only production enforcement
- Centralized secret management

## 10. Integrations

### Implemented or Partially Implemented

- Firebase Cloud Messaging for push notifications
- Redis for GPS event relay
- Celery optional mode for push notification delivery
- OSRM for free road routing
- Cloudinary optional storage backend
- OpenStreetMap tiles through Leaflet/flutter_map

### Not Yet Implemented

- Odoo ERP synchronization
- SAP ERP synchronization
- Fuel card integration
- Maintenance scheduling workflow
- Approval workflow engine
- Export jobs for enterprise reports
- Offline request form submission

## 11. Reliability and Operations

Implemented:

- Health endpoint
- Readiness endpoint with database and Redis checks
- Prometheus-style uptime metric endpoint
- Docker Compose for local services
- Optional OSRM setup script
- Alembic migrations
- Migration-chain tests
- Upload size limits
- GPS offline queue in mobile
- WebSocket reconnect is partly covered by polling fallback on trip detail

Needs more work:

- Full retry/backoff strategy for all mobile API calls
- Dead-letter handling for failed background jobs
- Structured application logs in all services
- Error tracking
- Dashboard for audit flags
- Production backup and restore runbook
- Load testing for 100+ users and frequent GPS uploads

## 12. Testing Status

Existing tests include:

- Security configuration validation
- API structure guard
- Migration chain guard
- Trip lifecycle helper tests

Recommended next tests:

- Auth login success/failure
- Role access tests for every router
- Requestor form submission with attachment
- Multi-request assignment to one task
- Driver start/arrival/complete lifecycle
- Arrival radius validation
- Final odometer and vehicle current KM update
- OSRM unavailable fallback
- WebSocket admin-only access
- Mobile model parsing tests
- End-to-end happy path test

## 13. Current Production Readiness Assessment

| Area | Status | Notes |
| --- | --- | --- |
| Core business workflow | Strong MVP | Request -> task -> trip -> completion works conceptually |
| Admin web app | Good MVP | Main operations are present |
| Driver mobile app | Good MVP | Trip lifecycle, GPS, attachment, history present |
| Requestor mobile app | Good MVP | Dashboard, request, history tabs present |
| Database design | Good foundation | Needs more indexing and audit coverage before enterprise scale |
| Security | Improving | Needs enterprise identity and token lifecycle hardening |
| Deployment | Partial | Docker and cloud docs exist, but full production deployment still needs validation |
| Observability | Basic | Health and metrics exist; logs/tracing/error tracking are limited |
| Integrations | Early | ERP integrations are architectural future work |
| Testing | Partial | Critical workflow coverage should be expanded |
| Reporting | Basic | Good start, but enterprise reports need filters, exports, and audit views |

## 14. Key Risks and Gaps

1. ERP integrations are not yet implemented.
   - Odoo and SAP mappings, sync queues, retries, and reconciliation screens are still needed.

2. Push notifications depend on Firebase configuration.
   - Builds without `google-services.json` disable Firebase push for Android.

3. OSRM must be prepared and running for road-following routes.
   - Without OSRM, route distance can still be estimated, but road polyline is unavailable.

4. Real phone login depends on LAN or production API reachability.
   - APK must be built with a reachable backend URL.
   - Backend must run on `0.0.0.0` for local phone testing.
   - Firewall and Wi-Fi isolation can block login.

5. Request arrangement depends on clean migrations.
   - Database schema must be migrated to latest Alembic head.

6. Audit flags are stored but not fully operationalized.
   - Admin needs an alert review and resolution workflow.

7. Maintenance logs exist in the model but do not yet have full UI/API workflow.

8. Mobile localized labels currently need source encoding review.
   - Some Burmese labels in mobile source should be checked to ensure they are stored as UTF-8 and displayed correctly.

9. Trip completion currently has a GPS fallback path.
   - If a fresh GPS fix is unavailable, the mobile app can complete using the destination coordinates. Decide whether enterprise policy requires final-destination radius validation before completion.

## 15. Recommended Next Upgrade Plan

### Phase 1 - Stabilize Current MVP

- Run all migrations from an empty database.
- Verify phone login with production-like API URL.
- Verify OSRM road route generation.
- Verify requestor -> admin arrange -> driver complete flow end to end.
- Add admin audit flag screen.
- Add tests for request assignment and trip completion.

### Phase 2 - Enterprise Controls

- Add refresh tokens and session revocation.
- Add password reset and account lockout.
- Add admin action audit logs.
- Add exportable reports.
- Add backup and restore documentation.
- Add structured logs and error tracking.

### Phase 3 - ERP Readiness

- Define Odoo/SAP canonical trip payload.
- Create integration mapping documents.
- Add outbound sync queue.
- Add retry and dead-letter handling.
- Add sync status per task/trip.
- Preserve planned vs actual values for ERP reconciliation.

### Phase 4 - Scale and Reliability

- Load test GPS upload at 5-second intervals.
- Add Redis/Celery monitoring.
- Add WebSocket reconnect strategy.
- Add indexes for high-volume trip, GPS, and request queries.
- Move uploads to object storage in production.
- Add uptime and alerting monitors.

## 16. Final Assessment

The system is a strong operational MVP with the right architecture direction for production:

- FastAPI is a good backend choice.
- PostgreSQL/PostGIS fits geofence and GPS data.
- React web is suitable for admin operations.
- Flutter mobile is suitable for driver and requestor workflows.
- Redis, WebSocket, Celery, OSRM, Docker, and Nginx are appropriate additions for enterprise growth.

The project should now be treated as a production hardening project, not a prototype. The biggest remaining work is not adding more screens; it is making the existing workflows reliable, testable, observable, secure, and integration-ready.
