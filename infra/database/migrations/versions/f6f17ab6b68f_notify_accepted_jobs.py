"""notify accepted jobs

Revision ID: f6f17ab6b68f
Revises: 60f1d924109c
Create Date: 2026-12-24 11:16:24.861870

"""
from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa


# revision identifiers, used by Alembic.
revision: str = 'f6f17ab6b68f'
down_revision: Union[str, Sequence[str], None] = '60f1d924109c'
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    op.execute(
        """
        CREATE FUNCTION notify_job_accepted()
        RETURNS TRIGGER
        LANGUAGE plpgsql
        AS $$
        BEGIN
            PERFORM pg_notify(
                'job_accepted',
                NEW.id::text
            );

            RETURN NEW;
        END;
        $$;
        """
    )

    op.execute(
        """
        CREATE TRIGGER trg_job_accepted
        AFTER INSERT ON jobs
        FOR EACH ROW
        WHEN (NEW.status = 'ACCEPTED')
        EXECUTE FUNCTION notify_job_accepted();
        """
    )


def downgrade() -> None:
    op.execute(
        """
        DROP TRIGGER IF EXISTS trg_job_accepted ON jobs;
        """
    )

    op.execute(
        """
        DROP FUNCTION IF EXISTS notify_job_accepted();
        """
    )
