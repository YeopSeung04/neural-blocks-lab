"""Add TOTP MFA state and login challenges.

Revision ID: 20260725_02
Revises: 20260724_01
Create Date: 2026-07-25
"""
from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa


revision: str = "20260725_02"
down_revision: Union[str, None] = "20260724_01"
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    connection = op.get_bind()
    inspector = sa.inspect(connection)
    user_columns = {
        item["name"]
        for item in inspector.get_columns("users")
    }
    additions = (
        ("mfa_secret_encrypted", sa.Text(), True, None),
        ("mfa_pending_secret_encrypted", sa.Text(), True, None),
        ("mfa_enabled_at", sa.Text(), True, None),
        (
            "mfa_recovery_hashes_json",
            sa.Text(),
            False,
            sa.text("'[]'"),
        ),
    )
    for name, column_type, nullable, default in additions:
        if name not in user_columns:
            op.add_column(
                "users",
                sa.Column(
                    name,
                    column_type,
                    nullable=nullable,
                    server_default=default,
                ),
            )

    inspector = sa.inspect(connection)
    if "mfa_challenges" not in inspector.get_table_names():
        op.create_table(
            "mfa_challenges",
            sa.Column("token_hash", sa.Text(), primary_key=True),
            sa.Column(
                "user_id",
                sa.Text(),
                sa.ForeignKey("users.id", ondelete="CASCADE"),
                nullable=False,
            ),
            sa.Column("expires_at", sa.Text(), nullable=False),
            sa.Column("used_at", sa.Text(), nullable=True),
            sa.Column("created_at", sa.Text(), nullable=False),
        )
    indexes = {
        item["name"]
        for item in sa.inspect(connection).get_indexes("mfa_challenges")
    }
    if "idx_mfa_challenges_user" not in indexes:
        op.create_index(
            "idx_mfa_challenges_user",
            "mfa_challenges",
            ["user_id", "created_at"],
        )


def downgrade() -> None:
    connection = op.get_bind()
    inspector = sa.inspect(connection)
    if "mfa_challenges" in inspector.get_table_names():
        op.drop_table("mfa_challenges")
    user_columns = {
        item["name"]
        for item in sa.inspect(connection).get_columns("users")
    }
    for name in (
        "mfa_recovery_hashes_json",
        "mfa_enabled_at",
        "mfa_pending_secret_encrypted",
        "mfa_secret_encrypted",
    ):
        if name in user_columns:
            op.drop_column("users", name)
