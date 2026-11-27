"""Add avatar_url to user_profile.

Revision ID: 0003_avatar_url
Revises: 0002_income_tags
Create Date: 2026-11-27
"""

from typing import Sequence, Union
from alembic import op
import sqlalchemy as sa

revision: str = "0003_avatar_url"
down_revision: Union[str, None] = "0002_income_tags"
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    op.add_column("user_profile", sa.Column("avatar_url", sa.Text(), nullable=True))


def downgrade() -> None:
    op.drop_column("user_profile", "avatar_url")
