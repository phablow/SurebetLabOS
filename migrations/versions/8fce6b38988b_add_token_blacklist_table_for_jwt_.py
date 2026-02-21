"""Add token_blacklist table for JWT revocation

Revision ID: 8fce6b38988b
Revises: 30c9d68c3a9d
Create Date: 2026-02-18 09:53:32.953749

"""
from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa


# revision identifiers, used by Alembic.
revision: str = '8fce6b38988b'
down_revision: Union[str, Sequence[str], None] = '30c9d68c3a9d'
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    """Upgrade schema."""
    # The token_blacklist table is already created in migration 30c9d68c3a9d
    # This migration is intentionally empty (placeholder for future changes)
    pass


def downgrade() -> None:
    """Downgrade schema."""
    # No changes to downgrade
    pass

