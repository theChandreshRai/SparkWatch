"""Allow a meter to be assigned to one resident.

Revision ID: 7f4b1d2c9a60
Revises: 61a70d59be54
"""

from alembic import op
import sqlalchemy as sa


revision = "7f4b1d2c9a60"
down_revision = "61a70d59be54"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.add_column("meters", sa.Column("assigned_user_id", sa.Integer(), nullable=True))
    op.create_foreign_key(
        "fk_meters_assigned_user_id_users", "meters", "users", ["assigned_user_id"], ["id"]
    )


def downgrade() -> None:
    op.drop_constraint("fk_meters_assigned_user_id_users", "meters", type_="foreignkey")
    op.drop_column("meters", "assigned_user_id")
