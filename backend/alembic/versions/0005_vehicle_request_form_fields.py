"""vehicle request form fields

Revision ID: 0005_vehicle_request_form_fields
Revises: 0004_vehicle_requests
Create Date: 2026-05-09 16:35:00
"""

from __future__ import annotations

from alembic import op
import sqlalchemy as sa


revision = "0005_vehicle_request_form_fields"
down_revision = "0004_vehicle_requests"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.add_column("vehicle_requests", sa.Column("requester_name", sa.String(length=120), nullable=True))
    op.add_column("vehicle_requests", sa.Column("employee_id", sa.String(length=80), nullable=True))
    op.add_column("vehicle_requests", sa.Column("department", sa.String(length=120), nullable=True))
    op.add_column("vehicle_requests", sa.Column("approver_name", sa.String(length=120), nullable=True))
    op.add_column("vehicle_requests", sa.Column("stop_points", sa.JSON(), nullable=True))
    op.add_column("vehicle_requests", sa.Column("arrival_at", sa.DateTime(timezone=True), nullable=True))
    op.add_column("vehicle_requests", sa.Column("activity_description", sa.Text(), nullable=True))
    op.add_column("vehicle_requests", sa.Column("requested_vehicle_type", sa.String(length=80), nullable=True))
    op.add_column("vehicle_requests", sa.Column("remark", sa.Text(), nullable=True))
    op.add_column("vehicle_requests", sa.Column("attachment_path", sa.String(length=500), nullable=True))
    op.add_column("vehicle_requests", sa.Column("attachment_name", sa.String(length=255), nullable=True))
    op.add_column("vehicle_requests", sa.Column("attachment_content_type", sa.String(length=120), nullable=True))
    op.add_column("vehicle_requests", sa.Column("attachment_size_bytes", sa.Integer(), nullable=True))


def downgrade() -> None:
    op.drop_column("vehicle_requests", "attachment_size_bytes")
    op.drop_column("vehicle_requests", "attachment_content_type")
    op.drop_column("vehicle_requests", "attachment_name")
    op.drop_column("vehicle_requests", "attachment_path")
    op.drop_column("vehicle_requests", "remark")
    op.drop_column("vehicle_requests", "requested_vehicle_type")
    op.drop_column("vehicle_requests", "activity_description")
    op.drop_column("vehicle_requests", "arrival_at")
    op.drop_column("vehicle_requests", "stop_points")
    op.drop_column("vehicle_requests", "approver_name")
    op.drop_column("vehicle_requests", "department")
    op.drop_column("vehicle_requests", "employee_id")
    op.drop_column("vehicle_requests", "requester_name")
