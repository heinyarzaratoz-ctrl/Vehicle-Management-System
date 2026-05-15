"""task stop actual arrival order

Revision ID: 0006_task_stop_arrival_order
Revises: 0005_vehicle_request_form_fields
Create Date: 2026-05-11 00:00:00
"""

from __future__ import annotations

from alembic import op
import sqlalchemy as sa


revision = "0006_task_stop_arrival_order"
down_revision = "0005_vehicle_request_form_fields"
branch_labels = None
depends_on = None


def upgrade() -> None:
    inspector = sa.inspect(op.get_bind())
    columns = {column["name"] for column in inspector.get_columns("task_stops")}
    if "actual_arrival_order" not in columns:
        op.add_column("task_stops", sa.Column("actual_arrival_order", sa.Integer(), nullable=True))


def downgrade() -> None:
    inspector = sa.inspect(op.get_bind())
    columns = {column["name"] for column in inspector.get_columns("task_stops")}
    if "actual_arrival_order" in columns:
        op.drop_column("task_stops", "actual_arrival_order")
