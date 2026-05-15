"""vehicle requests

Revision ID: 0004_vehicle_requests
Revises: 0003_trip_completion_attachment
Create Date: 2026-05-09 15:25:00
"""

from __future__ import annotations

from alembic import op
import sqlalchemy as sa
from sqlalchemy.dialects import postgresql


revision = "0004_vehicle_requests"
down_revision = "0003_trip_completion_attachment"
branch_labels = None
depends_on = None


vehicle_request_status_create = postgresql.ENUM("pending", "assigned", "rejected", name="vehiclerequeststatus")
vehicle_request_status = postgresql.ENUM("pending", "assigned", "rejected", name="vehiclerequeststatus", create_type=False)


def upgrade() -> None:
    op.execute("ALTER TYPE userrole ADD VALUE IF NOT EXISTS 'requestor'")
    vehicle_request_status_create.create(op.get_bind(), checkfirst=True)
    op.create_table(
        "vehicle_requests",
        sa.Column("id", sa.Integer(), nullable=False),
        sa.Column("requestor_id", sa.Integer(), nullable=False),
        sa.Column("purpose", sa.String(length=180), nullable=False),
        sa.Column("origin_name", sa.String(length=120), nullable=False),
        sa.Column("origin_address", sa.String(length=255), nullable=True),
        sa.Column("origin_latitude", sa.Float(), nullable=True),
        sa.Column("origin_longitude", sa.Float(), nullable=True),
        sa.Column("destination_name", sa.String(length=120), nullable=False),
        sa.Column("destination_address", sa.String(length=255), nullable=True),
        sa.Column("destination_latitude", sa.Float(), nullable=True),
        sa.Column("destination_longitude", sa.Float(), nullable=True),
        sa.Column("requested_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("passenger_count", sa.Integer(), nullable=False, server_default=sa.text("1")),
        sa.Column("notes", sa.Text(), nullable=True),
        sa.Column("status", vehicle_request_status, nullable=False, server_default=sa.text("'pending'::vehiclerequeststatus")),
        sa.Column("assigned_vehicle_id", sa.Integer(), nullable=True),
        sa.Column("assigned_driver_id", sa.Integer(), nullable=True),
        sa.Column("admin_note", sa.Text(), nullable=True),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False, server_default=sa.text("CURRENT_TIMESTAMP")),
        sa.Column("updated_at", sa.DateTime(timezone=True), nullable=False, server_default=sa.text("CURRENT_TIMESTAMP")),
        sa.ForeignKeyConstraint(["assigned_driver_id"], ["drivers.id"]),
        sa.ForeignKeyConstraint(["assigned_vehicle_id"], ["vehicles.id"]),
        sa.ForeignKeyConstraint(["requestor_id"], ["users.id"]),
        sa.PrimaryKeyConstraint("id"),
    )
    op.create_index(op.f("ix_vehicle_requests_requestor_id"), "vehicle_requests", ["requestor_id"], unique=False)


def downgrade() -> None:
    op.drop_index(op.f("ix_vehicle_requests_requestor_id"), table_name="vehicle_requests")
    op.drop_table("vehicle_requests")
    vehicle_request_status_create.drop(op.get_bind(), checkfirst=True)
