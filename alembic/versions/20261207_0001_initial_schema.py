"""initial schema

Revision ID: 20261207_0001
Revises:
Create Date: 2026-12-07 00:00:00.000000
"""

from collections.abc import Sequence

import sqlalchemy as sa

from alembic import op

revision: str = "20261207_0001"
down_revision: str | Sequence[str] | None = None
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None


def upgrade() -> None:
    op.create_table(
        "users",
        sa.Column("id", sa.Uuid(), primary_key=True, nullable=False),
        sa.Column("full_name", sa.String(length=120), nullable=False),
        sa.Column("email", sa.String(length=160), nullable=False),
        sa.Column("password_hash", sa.String(length=255), nullable=False),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
    )
    op.create_index("ix_users_email", "users", ["email"], unique=True)

    op.create_table(
        "short_links",
        sa.Column("id", sa.Uuid(), primary_key=True, nullable=False),
        sa.Column(
            "owner_id",
            sa.Uuid(),
            sa.ForeignKey("users.id", ondelete="CASCADE"),
            nullable=False,
        ),
        sa.Column("code", sa.String(length=64), nullable=False),
        sa.Column("original_url", sa.Text(), nullable=False),
        sa.Column("title", sa.String(length=160), nullable=True),
        sa.Column("is_active", sa.Boolean(), nullable=False, server_default=sa.true()),
        sa.Column("expires_at", sa.DateTime(timezone=True), nullable=True),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("updated_at", sa.DateTime(timezone=True), nullable=False),
    )
    op.create_index("ix_short_links_owner_id", "short_links", ["owner_id"], unique=False)
    op.create_index("ix_short_links_code", "short_links", ["code"], unique=True)
    op.create_index(
        "ix_short_links_owner_active",
        "short_links",
        ["owner_id", "is_active"],
        unique=False,
    )

    op.create_table(
        "click_events",
        sa.Column("id", sa.Uuid(), primary_key=True, nullable=False),
        sa.Column(
            "short_link_id",
            sa.Uuid(),
            sa.ForeignKey("short_links.id", ondelete="CASCADE"),
            nullable=False,
        ),
        sa.Column("clicked_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("ip_hash", sa.String(length=64), nullable=False),
        sa.Column("user_agent", sa.Text(), nullable=True),
        sa.Column("referrer", sa.String(length=512), nullable=True),
    )
    op.create_index(
        "ix_click_events_short_link_id",
        "click_events",
        ["short_link_id"],
        unique=False,
    )
    op.create_index(
        "ix_click_events_link_clicked_at",
        "click_events",
        ["short_link_id", "clicked_at"],
        unique=False,
    )


def downgrade() -> None:
    op.drop_index("ix_click_events_link_clicked_at", table_name="click_events")
    op.drop_index("ix_click_events_short_link_id", table_name="click_events")
    op.drop_table("click_events")

    op.drop_index("ix_short_links_owner_active", table_name="short_links")
    op.drop_index("ix_short_links_code", table_name="short_links")
    op.drop_index("ix_short_links_owner_id", table_name="short_links")
    op.drop_table("short_links")

    op.drop_index("ix_users_email", table_name="users")
    op.drop_table("users")
