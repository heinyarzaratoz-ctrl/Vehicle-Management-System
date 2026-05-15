"""initial schema

Revision ID: 0001_initial_schema
Revises:
Create Date: 2026-05-01 18:20:00
"""

from __future__ import annotations

from alembic import op
import sqlalchemy as sa
from geoalchemy2 import Geography


# revision identifiers, used by Alembic.
revision = "0001_initial_schema"
down_revision = None
branch_labels = None
depends_on = None


user_role = sa.Enum("admin", "driver", name="userrole")
driver_type = sa.Enum("staff", "freelance", name="drivertype")
vehicle_type = sa.Enum("internal", "external", name="vehicletype")
task_status = sa.Enum("pending", "assigned", "in_progress", "completed", "cancelled", name="taskstatus")
trip_status = sa.Enum("not_started", "started", "arrived", "completed", name="tripstatus")
audit_type = sa.Enum(
    "route_deviation",
    "geofence_miss",
    "mileage_discrepancy",
    name="audittype",
)


def upgrade() -> None:
    op.execute("CREATE EXTENSION IF NOT EXISTS postgis")

    op.create_table(
        "users",
        sa.Column("id", sa.Integer(), nullable=False),
        sa.Column("full_name", sa.String(length=120), nullable=False),
        sa.Column("email", sa.String(length=120), nullable=False),
        sa.Column("hashed_password", sa.String(length=255), nullable=False),
        sa.Column("role", user_role, nullable=False),
        sa.Column("is_active", sa.Boolean(), nullable=False, server_default=sa.text("TRUE")),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False, server_default=sa.text("CURRENT_TIMESTAMP")),
        sa.PrimaryKeyConstraint("id"),
    )
    op.create_index(op.f("ix_users_email"), "users", ["email"], unique=True)
    op.create_index(op.f("ix_users_id"), "users", ["id"], unique=False)

    op.create_table(
        "geofences",
        sa.Column("id", sa.Integer(), nullable=False),
        sa.Column("name", sa.String(length=120), nullable=False),
        sa.Column("latitude", sa.Float(), nullable=False),
        sa.Column("longitude", sa.Float(), nullable=False),
        sa.Column("township", sa.String(length=120), nullable=True),
        sa.Column("address", sa.String(length=255), nullable=True),
        sa.Column("radius_meters", sa.Float(), nullable=False),
        sa.Column("is_active", sa.Boolean(), nullable=False, server_default=sa.text("TRUE")),
        sa.Column("center", Geography(geometry_type="POINT", srid=4326), nullable=False),
        sa.PrimaryKeyConstraint("id"),
    )
    op.create_index("ix_geofences_center", "geofences", ["center"], unique=False, postgresql_using="gist")

    op.create_table(
        "vehicles",
        sa.Column("id", sa.Integer(), nullable=False),
        sa.Column("name", sa.String(length=120), nullable=False),
        sa.Column("vehicle_type", vehicle_type, nullable=False),
        sa.Column("license_plate", sa.String(length=30), nullable=False),
        sa.Column("vehicle_category", sa.String(length=30), nullable=True),
        sa.Column("fuel_type", sa.String(length=30), nullable=True),
        sa.Column("brand", sa.String(length=120), nullable=True),
        sa.Column("model", sa.String(length=120), nullable=True),
        sa.Column("manufacture_year", sa.Integer(), nullable=True),
        sa.Column("color", sa.String(length=60), nullable=True),
        sa.Column("current_kilo", sa.Float(), nullable=False, server_default=sa.text("0")),
        sa.Column("is_active", sa.Boolean(), nullable=False, server_default=sa.text("TRUE")),
        sa.PrimaryKeyConstraint("id"),
    )
    op.create_index(op.f("ix_vehicles_license_plate"), "vehicles", ["license_plate"], unique=True)

    op.create_table(
        "drivers",
        sa.Column("id", sa.Integer(), nullable=False),
        sa.Column("user_id", sa.Integer(), nullable=False),
        sa.Column("driver_type", driver_type, nullable=False, server_default=sa.text("'staff'")),
        sa.Column("phone_number", sa.String(length=50), nullable=True),
        sa.Column("license_number", sa.String(length=80), nullable=True),
        sa.ForeignKeyConstraint(["user_id"], ["users.id"]),
        sa.PrimaryKeyConstraint("id"),
        sa.UniqueConstraint("user_id"),
    )

    op.create_table(
        "user_device_tokens",
        sa.Column("id", sa.Integer(), nullable=False),
        sa.Column("user_id", sa.Integer(), nullable=False),
        sa.Column("token", sa.String(length=512), nullable=False),
        sa.Column("platform", sa.String(length=30), nullable=False, server_default=sa.text("'android'")),
        sa.Column("is_active", sa.Boolean(), nullable=False, server_default=sa.text("TRUE")),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False, server_default=sa.text("CURRENT_TIMESTAMP")),
        sa.Column("updated_at", sa.DateTime(timezone=True), nullable=False, server_default=sa.text("CURRENT_TIMESTAMP")),
        sa.ForeignKeyConstraint(["user_id"], ["users.id"]),
        sa.PrimaryKeyConstraint("id"),
    )
    op.create_index(op.f("ix_user_device_tokens_token"), "user_device_tokens", ["token"], unique=True)
    op.create_index(op.f("ix_user_device_tokens_user_id"), "user_device_tokens", ["user_id"], unique=False)

    op.create_table(
        "tasks",
        sa.Column("id", sa.Integer(), nullable=False),
        sa.Column("title", sa.String(length=180), nullable=False),
        sa.Column("description", sa.Text(), nullable=True),
        sa.Column("origin_name", sa.String(length=120), nullable=False),
        sa.Column("origin_address", sa.String(length=255), nullable=True),
        sa.Column("origin_latitude", sa.Float(), nullable=False),
        sa.Column("origin_longitude", sa.Float(), nullable=False),
        sa.Column("destination_name", sa.String(length=120), nullable=False),
        sa.Column("destination_address", sa.String(length=255), nullable=True),
        sa.Column("destination_latitude", sa.Float(), nullable=False),
        sa.Column("destination_longitude", sa.Float(), nullable=False),
        sa.Column("scheduled_at", sa.DateTime(timezone=True), nullable=True),
        sa.Column("estimated_distance_km", sa.Float(), nullable=True),
        sa.Column("status", task_status, nullable=False, server_default=sa.text("'pending'")),
        sa.Column("vehicle_id", sa.Integer(), nullable=False),
        sa.Column("driver_id", sa.Integer(), nullable=False),
        sa.Column("geofence_id", sa.Integer(), nullable=True),
        sa.Column("created_by_id", sa.Integer(), nullable=False),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False, server_default=sa.text("CURRENT_TIMESTAMP")),
        sa.ForeignKeyConstraint(["created_by_id"], ["users.id"]),
        sa.ForeignKeyConstraint(["driver_id"], ["drivers.id"]),
        sa.ForeignKeyConstraint(["geofence_id"], ["geofences.id"]),
        sa.ForeignKeyConstraint(["vehicle_id"], ["vehicles.id"]),
        sa.PrimaryKeyConstraint("id"),
    )

    op.create_table(
        "maintenance_logs",
        sa.Column("id", sa.Integer(), nullable=False),
        sa.Column("vehicle_id", sa.Integer(), nullable=False),
        sa.Column("service_date", sa.DateTime(timezone=True), nullable=False),
        sa.Column("odometer_km", sa.Float(), nullable=False),
        sa.Column("cost", sa.Numeric(10, 2), nullable=True),
        sa.Column("notes", sa.Text(), nullable=True),
        sa.ForeignKeyConstraint(["vehicle_id"], ["vehicles.id"]),
        sa.PrimaryKeyConstraint("id"),
    )

    op.create_table(
        "task_stops",
        sa.Column("id", sa.Integer(), nullable=False),
        sa.Column("task_id", sa.Integer(), nullable=False),
        sa.Column("stop_order", sa.Integer(), nullable=False),
        sa.Column("name", sa.String(length=120), nullable=False),
        sa.Column("address", sa.String(length=255), nullable=True),
        sa.Column("latitude", sa.Float(), nullable=False),
        sa.Column("longitude", sa.Float(), nullable=False),
        sa.Column("geofence_id", sa.Integer(), nullable=True),
        sa.Column("completed_at", sa.DateTime(timezone=True), nullable=True),
        sa.ForeignKeyConstraint(["geofence_id"], ["geofences.id"]),
        sa.ForeignKeyConstraint(["task_id"], ["tasks.id"]),
        sa.PrimaryKeyConstraint("id"),
    )
    op.create_index(op.f("ix_task_stops_task_id"), "task_stops", ["task_id"], unique=False)

    op.create_table(
        "trips",
        sa.Column("id", sa.Integer(), nullable=False),
        sa.Column("task_id", sa.Integer(), nullable=False),
        sa.Column("started_at", sa.DateTime(timezone=True), nullable=True),
        sa.Column("arrived_at", sa.DateTime(timezone=True), nullable=True),
        sa.Column("completed_at", sa.DateTime(timezone=True), nullable=True),
        sa.Column("start_kilo", sa.Float(), nullable=True),
        sa.Column("end_kilo", sa.Float(), nullable=True),
        sa.Column("actual_distance_km", sa.Float(), nullable=False, server_default=sa.text("0")),
        sa.Column("verified_distance_km", sa.Float(), nullable=True),
        sa.Column("deviation_percent", sa.Float(), nullable=False, server_default=sa.text("0")),
        sa.Column("status", trip_status, nullable=False, server_default=sa.text("'not_started'")),
        sa.Column("route_polyline", sa.JSON(), nullable=True),
        sa.Column("current_stop_order", sa.Integer(), nullable=False, server_default=sa.text("1")),
        sa.Column("total_stops", sa.Integer(), nullable=False, server_default=sa.text("1")),
        sa.ForeignKeyConstraint(["task_id"], ["tasks.id"]),
        sa.PrimaryKeyConstraint("id"),
        sa.UniqueConstraint("task_id"),
    )

    op.create_table(
        "audit_flags",
        sa.Column("id", sa.Integer(), nullable=False),
        sa.Column("trip_id", sa.Integer(), nullable=False),
        sa.Column("flag_type", audit_type, nullable=False),
        sa.Column("severity", sa.String(length=40), nullable=False, server_default=sa.text("'medium'")),
        sa.Column("message", sa.Text(), nullable=False),
        sa.Column("metadata", sa.JSON(), nullable=True),
        sa.Column("resolved", sa.Boolean(), nullable=False, server_default=sa.text("FALSE")),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False, server_default=sa.text("CURRENT_TIMESTAMP")),
        sa.ForeignKeyConstraint(["trip_id"], ["trips.id"]),
        sa.PrimaryKeyConstraint("id"),
    )
    op.create_index(op.f("ix_audit_flags_trip_id"), "audit_flags", ["trip_id"], unique=False)

    op.create_table(
        "gps_logs",
        sa.Column("id", sa.Integer(), nullable=False),
        sa.Column("trip_id", sa.Integer(), nullable=False),
        sa.Column("latitude", sa.Float(), nullable=False),
        sa.Column("longitude", sa.Float(), nullable=False),
        sa.Column("speed_kph", sa.Float(), nullable=True),
        sa.Column("heading", sa.Float(), nullable=True),
        sa.Column("odometer_km", sa.Float(), nullable=True),
        sa.Column("recorded_at", sa.DateTime(timezone=True), nullable=False, server_default=sa.text("CURRENT_TIMESTAMP")),
        sa.Column("point", Geography(geometry_type="POINT", srid=4326), nullable=False),
        sa.ForeignKeyConstraint(["trip_id"], ["trips.id"]),
        sa.PrimaryKeyConstraint("id"),
    )
    op.create_index("ix_gps_logs_point", "gps_logs", ["point"], unique=False, postgresql_using="gist")
    op.create_index(op.f("ix_gps_logs_trip_id"), "gps_logs", ["trip_id"], unique=False)


def downgrade() -> None:
    op.drop_index(op.f("ix_gps_logs_trip_id"), table_name="gps_logs")
    op.drop_index("ix_gps_logs_point", table_name="gps_logs", postgresql_using="gist")
    op.drop_table("gps_logs")

    op.drop_index(op.f("ix_audit_flags_trip_id"), table_name="audit_flags")
    op.drop_table("audit_flags")

    op.drop_table("trips")

    op.drop_index(op.f("ix_task_stops_task_id"), table_name="task_stops")
    op.drop_table("task_stops")

    op.drop_table("maintenance_logs")
    op.drop_table("tasks")

    op.drop_index(op.f("ix_user_device_tokens_user_id"), table_name="user_device_tokens")
    op.drop_index(op.f("ix_user_device_tokens_token"), table_name="user_device_tokens")
    op.drop_table("user_device_tokens")

    op.drop_table("drivers")

    op.drop_index(op.f("ix_vehicles_license_plate"), table_name="vehicles")
    op.drop_table("vehicles")

    op.drop_index("ix_geofences_center", table_name="geofences", postgresql_using="gist")
    op.drop_table("geofences")

    op.drop_index(op.f("ix_users_id"), table_name="users")
    op.drop_index(op.f("ix_users_email"), table_name="users")
    op.drop_table("users")

    audit_type.drop(op.get_bind(), checkfirst=True)
    trip_status.drop(op.get_bind(), checkfirst=True)
    task_status.drop(op.get_bind(), checkfirst=True)
    vehicle_type.drop(op.get_bind(), checkfirst=True)
    driver_type.drop(op.get_bind(), checkfirst=True)
    user_role.drop(op.get_bind(), checkfirst=True)
