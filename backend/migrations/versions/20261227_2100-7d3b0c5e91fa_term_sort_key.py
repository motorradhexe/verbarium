"""term_entries: a normalised key for alphabetical order

Existing entries get theirs here; the application maintains it from then on.

Revision ID: 7d3b0c5e91fa
Revises: cd684d600a14
Create Date: 2026-12-27 21:00:00.000000

"""
import unicodedata
from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa

# revision identifiers, used by Alembic.
revision: str = '7d3b0c5e91fa'
down_revision: Union[str, Sequence[str], None] = 'cd684d600a14'
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def _normalise(value: str) -> str:
    # A copy of app.core.text.normalise as of this revision: a migration must
    # keep doing what it did when the application changes.
    decomposed = unicodedata.normalize('NFKD', value.casefold())
    return ''.join(c for c in decomposed if not unicodedata.combining(c))


def upgrade() -> None:
    with op.batch_alter_table('term_entries', schema=None) as batch_op:
        batch_op.add_column(sa.Column('term_sort', sa.Text(), server_default='', nullable=False))

    entries = sa.table(
        'term_entries', sa.column('id', sa.Uuid), sa.column('term'), sa.column('term_sort')
    )
    connection = op.get_bind()
    rows = connection.execute(sa.select(entries.c.id, entries.c.term)).all()
    if rows:
        connection.execute(
            entries.update()
            .where(entries.c.id == sa.bindparam('entry_id'))
            .values(term_sort=sa.bindparam('key')),
            [{'entry_id': row.id, 'key': _normalise(row.term)} for row in rows],
        )


def downgrade() -> None:
    with op.batch_alter_table('term_entries', schema=None) as batch_op:
        batch_op.drop_column('term_sort')
