"""Add profile avatar fields to users

avatar_kind picks what members see next to the user's name: 'emoji'
(avatar_emoji) or 'google' (google_avatar_url, kept in sync from the
Supabase JWT's user_metadata on each request); null falls back to initials.

Revision ID: 0023
Revises: 0022
Create Date: 2026-12-01
"""
import sqlalchemy as sa

from alembic import op

revision = "0023"
down_revision = "0022"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.add_column("users", sa.Column("avatar_kind", sa.String(10), nullable=True))
    op.add_column("users", sa.Column("avatar_emoji", sa.String(32), nullable=True))
    op.add_column("users", sa.Column("google_avatar_url", sa.Text(), nullable=True))


def downgrade() -> None:
    op.drop_column("users", "google_avatar_url")
    op.drop_column("users", "avatar_emoji")
    op.drop_column("users", "avatar_kind")
