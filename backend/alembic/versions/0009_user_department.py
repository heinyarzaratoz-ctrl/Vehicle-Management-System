"""add department to users

Revision ID: 0009_user_department
Revises: 0008_request_task_link
Create Date: 2026-05-14
"""

from alembic import op
import sqlalchemy as sa


revision = "0009_user_department"
down_revision = "0008_request_task_link"
branch_labels = None
depends_on = None


def upgrade() -> None:
    inspector = sa.inspect(op.get_bind())
    columns = {column["name"] for column in inspector.get_columns("users")}
    if "department" not in columns:
        op.add_column("users", sa.Column("department", sa.String(length=120), nullable=True))


def downgrade() -> None:
    inspector = sa.inspect(op.get_bind())
    columns = {column["name"] for column in inspector.get_columns("users")}
    if "department" in columns:
        op.drop_column("users", "department")
