"""rename_username_to_userid_fullname_to_username

Revision ID: 74903193d9b5
Revises: a43f1924a79a
Create Date: 2026-04-01 11:41:01.787542

"""
from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa


# revision identifiers, used by Alembic.
revision: str = '74903193d9b5'
down_revision: Union[str, Sequence[str], None] = 'a43f1924a79a'
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    """Upgrade schema."""
    # username → userid (rename, keep unique + NOT NULL)
    op.alter_column('users', 'username', new_column_name='userid',
                    existing_type=sa.String(length=50), nullable=False)
    op.drop_constraint('users_username_key', 'users', type_='unique')
    op.create_unique_constraint('users_userid_key', 'users', ['userid'])

    # full_name → username (rename, nullable)
    op.alter_column('users', 'full_name', new_column_name='username',
                    existing_type=sa.String(length=100), nullable=True)


def downgrade() -> None:
    """Downgrade schema."""
    # username → full_name
    op.alter_column('users', 'username', new_column_name='full_name',
                    existing_type=sa.String(length=100), nullable=True)

    # userid → username (keep unique + NOT NULL)
    op.drop_constraint('users_userid_key', 'users', type_='unique')
    op.alter_column('users', 'userid', new_column_name='username',
                    existing_type=sa.String(length=50), nullable=False)
    op.create_unique_constraint('users_username_key', 'users', ['username'])
