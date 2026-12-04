"""Store detected alerts for readings.

Revision ID: 9a2f0e6b7c81
Revises: 7f4b1d2c9a60
"""

from alembic import op
import sqlalchemy as sa


revision = "9a2f0e6b7c81"
down_revision = "7f4b1d2c9a60"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.create_table(
        "alerts",
        sa.Column("id", sa.Integer(), primary_key=True),
        sa.Column("meter_id", sa.Integer(), sa.ForeignKey("meters.id"), nullable=False),
        sa.Column("reading_id", sa.Integer(), sa.ForeignKey("readings.id"), nullable=True),
        sa.Column("rule", sa.String(length=50), nullable=False),
        sa.Column("severity", sa.String(length=20), nullable=False),
        sa.Column("message", sa.String(length=500), nullable=False),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("status", sa.String(length=20), nullable=False),
        sa.CheckConstraint("status IN ('new', 'acknowledged', 'resolved')"),
        sa.UniqueConstraint("reading_id", "rule"),
    )


def downgrade() -> None:
    op.drop_table("alerts")
