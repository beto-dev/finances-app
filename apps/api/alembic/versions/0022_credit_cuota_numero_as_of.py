"""Add cuota_numero_as_of to credits

The stored cuota_numero is now a baseline: the API adds every matching
"Pago Cuota" charge dated after cuota_numero_as_of, so the credit advances
on its own as checking statements are uploaded. Existing rows are anchored
to the day they were created.

Revision ID: 0022
Revises: 0021
Create Date: 2026-11-30
"""
import sqlalchemy as sa

from alembic import op

revision = "0022"
down_revision = "0021"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.add_column(
        "credits",
        sa.Column("cuota_numero_as_of", sa.Date(), nullable=False, server_default=sa.func.current_date()),
    )
    op.execute("UPDATE credits SET cuota_numero_as_of = created_at::date")


def downgrade() -> None:
    op.drop_column("credits", "cuota_numero_as_of")
