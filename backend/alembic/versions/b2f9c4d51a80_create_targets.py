"""Create building savings targets.

Revision ID: b2f9c4d51a80
Revises: 9a2f0e6b7c81
"""

from alembic import op
import sqlalchemy as sa

revision = "b2f9c4d51a80"
down_revision = "9a2f0e6b7c81"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.create_table(
        "targets",
        sa.Column("id", sa.Integer(), primary_key=True),
        sa.Column("building_id", sa.Integer(), sa.ForeignKey("buildings.id"), nullable=False),
        sa.Column("meter_type", sa.String(length=20), nullable=False),
        sa.Column("period_start", sa.Date(), nullable=False),
        sa.Column("period_end", sa.Date(), nullable=False),
        sa.Column("target_usage", sa.Float(), nullable=False),
        sa.Column("created_by", sa.Integer(), sa.ForeignKey("users.id"), nullable=False),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
        sa.CheckConstraint("meter_type IN ('electricity', 'water')"),
        sa.CheckConstraint("target_usage > 0"),
        sa.CheckConstraint("period_end >= period_start"),
        sa.UniqueConstraint("building_id", "meter_type", "period_start", "period_end"),
    )


def downgrade() -> None:
    op.drop_table("targets")
