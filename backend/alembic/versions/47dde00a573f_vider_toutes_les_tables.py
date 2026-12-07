"""vider toutes les tables

Revision ID: 47dde00a573f
Revises: 04eb3aaf80fc
Create Date: 2026-12-05 10:33:50.109195

"""
from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa


# revision identifiers, used by Alembic.
revision: str = '47dde00a573f'
down_revision: Union[str, Sequence[str], None] = '04eb3aaf80fc'
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    op.execute("""
        TRUNCATE TABLE
            collectors,
            collector_commands,
            capture_sessions
        RESTART IDENTITY CASCADE;
    """)


def downgrade() -> None:
    """Downgrade schema."""
    pass
