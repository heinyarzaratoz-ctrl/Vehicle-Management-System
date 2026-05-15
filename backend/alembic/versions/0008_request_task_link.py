"""link vehicle requests to assigned tasks

Revision ID: 0008_request_task_link
Revises: 0007_user_employee_id
Create Date: 2026-05-12
"""

from alembic import op
import sqlalchemy as sa


revision = "0008_request_task_link"
down_revision = "0007_user_employee_id"
branch_labels = None
depends_on = None


def upgrade() -> None:
    inspector = sa.inspect(op.get_bind())
    columns = {column["name"] for column in inspector.get_columns("vehicle_requests")}
    if "assigned_task_id" not in columns:
        op.add_column("vehicle_requests", sa.Column("assigned_task_id", sa.Integer(), nullable=True))

    foreign_keys = {foreign_key["name"] for foreign_key in inspector.get_foreign_keys("vehicle_requests")}
    if "fk_vehicle_requests_assigned_task_id_tasks" not in foreign_keys:
        op.create_foreign_key(
            "fk_vehicle_requests_assigned_task_id_tasks",
            "vehicle_requests",
            "tasks",
            ["assigned_task_id"],
            ["id"],
        )


def downgrade() -> None:
    inspector = sa.inspect(op.get_bind())
    foreign_keys = {foreign_key["name"] for foreign_key in inspector.get_foreign_keys("vehicle_requests")}
    if "fk_vehicle_requests_assigned_task_id_tasks" in foreign_keys:
        op.drop_constraint("fk_vehicle_requests_assigned_task_id_tasks", "vehicle_requests", type_="foreignkey")
    columns = {column["name"] for column in inspector.get_columns("vehicle_requests")}
    if "assigned_task_id" in columns:
        op.drop_column("vehicle_requests", "assigned_task_id")
