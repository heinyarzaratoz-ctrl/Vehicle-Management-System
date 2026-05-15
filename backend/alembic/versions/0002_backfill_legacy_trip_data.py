"""backfill legacy trip data

Revision ID: 0002_backfill_legacy_trip_data
Revises: 0001_initial_schema
Create Date: 2026-05-01 18:25:00
"""

from __future__ import annotations

from alembic import op
import sqlalchemy as sa


# revision identifiers, used by Alembic.
revision = "0002_backfill_legacy_trip_data"
down_revision = "0001_initial_schema"
branch_labels = None
depends_on = None


def upgrade() -> None:
    bind = op.get_bind()

    bind.execute(
        sa.text(
            """
            INSERT INTO task_stops (task_id, stop_order, name, latitude, longitude, geofence_id)
            SELECT t.id, 1, t.destination_name, t.destination_latitude, t.destination_longitude, t.geofence_id
            FROM tasks t
            WHERE NOT EXISTS (
                SELECT 1
                FROM task_stops ts
                WHERE ts.task_id = t.id
            )
            """
        )
    )

    bind.execute(
        sa.text(
            """
            UPDATE trips tr
            SET total_stops = COALESCE(stop_counts.stop_count, 1)
            FROM (
                SELECT task_id, COUNT(*) AS stop_count
                FROM task_stops
                GROUP BY task_id
            ) AS stop_counts
            WHERE tr.task_id = stop_counts.task_id
            """
        )
    )


def downgrade() -> None:
    # This backfill is intentionally non-reversible.
    pass
