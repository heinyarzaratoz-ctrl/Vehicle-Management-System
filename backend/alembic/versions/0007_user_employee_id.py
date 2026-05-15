"""user employee id

Revision ID: 0007_user_employee_id
Revises: 0006_task_stop_arrival_order
Create Date: 2026-05-12 00:00:00
"""

from __future__ import annotations

from alembic import op
import sqlalchemy as sa


revision = "0007_user_employee_id"
down_revision = "0006_task_stop_arrival_order"
branch_labels = None
depends_on = None


def upgrade() -> None:
    inspector = sa.inspect(op.get_bind())
    columns = {column["name"] for column in inspector.get_columns("users")}
    if "employee_id" not in columns:
        op.add_column("users", sa.Column("employee_id", sa.String(length=80), nullable=True))
    op.execute("UPDATE users SET employee_id = 'USR-' || id WHERE employee_id IS NULL")
    op.alter_column("users", "employee_id", existing_type=sa.String(length=80), nullable=False)
    indexes = {index["name"] for index in inspector.get_indexes("users")}
    if "ix_users_employee_id" not in indexes:
        op.create_index("ix_users_employee_id", "users", ["employee_id"], unique=True)


def downgrade() -> None:
    inspector = sa.inspect(op.get_bind())
    indexes = {index["name"] for index in inspector.get_indexes("users")}
    if "ix_users_employee_id" in indexes:
        op.drop_index("ix_users_employee_id", table_name="users")
    columns = {column["name"] for column in inspector.get_columns("users")}
    if "employee_id" in columns:
        op.drop_column("users", "employee_id")
