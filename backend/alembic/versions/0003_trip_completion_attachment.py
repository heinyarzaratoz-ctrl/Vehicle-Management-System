"""trip completion attachment

Revision ID: 0003_trip_completion_attachment
Revises: 0002_backfill_legacy_trip_data
Create Date: 2026-05-09 14:30:00
"""

from __future__ import annotations

from alembic import op
import sqlalchemy as sa


revision = "0003_trip_completion_attachment"
down_revision = "0002_backfill_legacy_trip_data"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.add_column("trips", sa.Column("completion_attachment_path", sa.String(length=500), nullable=True))
    op.add_column("trips", sa.Column("completion_attachment_name", sa.String(length=255), nullable=True))
    op.add_column("trips", sa.Column("completion_attachment_content_type", sa.String(length=120), nullable=True))
    op.add_column("trips", sa.Column("completion_attachment_size_bytes", sa.Integer(), nullable=True))


def downgrade() -> None:
    op.drop_column("trips", "completion_attachment_size_bytes")
    op.drop_column("trips", "completion_attachment_content_type")
    op.drop_column("trips", "completion_attachment_name")
    op.drop_column("trips", "completion_attachment_path")
