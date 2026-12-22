"""designations: every designation its own record (D20)

Synonyms and NoGo alternatives were JSON lists of strings on the term entry.
Each becomes a row in `designations`, next to the preferred term, so that
every designation can carry a usage status, note, grammar, and source.

Revision ID: 1ce6c38456da
Revises: a46f32d215e7
Create Date: 2026-12-11 10:25:55.561509

"""
import uuid
from typing import Sequence, Union

import sqlalchemy as sa
from alembic import op

# revision identifiers, used by Alembic.
revision: str = '1ce6c38456da'
down_revision: Union[str, Sequence[str], None] = 'a46f32d215e7'
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def _enum(name: str, *values: str) -> sa.Enum:
    return sa.Enum(*values, name=name, native_enum=False, create_constraint=True)


# Lightweight table views for the data copy. Declared here rather than
# imported from the models, which describe whatever the schema is today, not
# what it was at this revision.
_term_entries_before = sa.table(
    'term_entries',
    sa.column('id', sa.Uuid()),
    sa.column('term', sa.String()),
    sa.column('synonyms', sa.JSON()),
    sa.column('nogo_alternatives', sa.JSON()),
)
_designations = sa.table(
    'designations',
    sa.column('id', sa.Uuid()),
    sa.column('term_entry_id', sa.Uuid()),
    sa.column('position', sa.Integer()),
    sa.column('text', sa.String()),
    sa.column('usage_status', sa.String()),
)


#: designations.text is VARCHAR(500); the old JSON lists had no limit.
MAX_TEXT = 500


def _refuse_unmigratable(rows: list[dict], blank_terms: list) -> None:
    """Stop before any change if legacy data cannot become valid designations.

    Two cases. A designation longer than designations.text allows:
    PostgreSQL would fail halfway through the insert, SQLite would store it
    silently, and cutting terminology short is not an option. And a preferred
    term that is only whitespace, which the old schema accepted: the entry
    would end up without a preferred designation, which the new model
    requires. Either way the migration names the entries to fix and stops.
    """
    if blank_terms:
        ids = '\n'.join(f'  term entry {entry_id}' for entry_id in blank_terms)
        raise RuntimeError(
            f"{len(blank_terms)} term entr{'y has' if len(blank_terms) == 1 else 'ies have'}"
            " a blank preferred term and cannot be migrated:\n"
            f"{ids}\n"
            "Give them a term (or delete them) on the current version, then run the"
            " upgrade again. Nothing has been changed."
        )
    overlong = [row for row in rows if len(row['text']) > MAX_TEXT]
    if overlong:
        details = '\n'.join(
            f"  term entry {row['term_entry_id']}: {len(row['text'])} characters"
            f" ({row['usage_status']}): {row['text'][:60]}…"
            for row in overlong
        )
        raise RuntimeError(
            f"{len(overlong)} designation(s) are longer than {MAX_TEXT} characters and"
            " cannot be migrated:\n"
            f"{details}\n"
            "Shorten them (or move the text into the entry's notes) on the current"
            " version, then run the upgrade again. Nothing has been changed."
        )


def upgrade() -> None:
    # Existing data: the term becomes the preferred designation, synonyms
    # admitted ones, NoGo alternatives forbidden ones — in that order. Read
    # and checked before the schema changes, so a refusal leaves the
    # database exactly as it was.
    connection = op.get_bind()
    rows = []
    blank_terms = []
    for entry_id, term, synonyms, nogo in connection.execute(sa.select(_term_entries_before)):
        if not (term or '').strip():
            blank_terms.append(entry_id)
        texts = [(term, 'preferred')]
        texts += [(text, 'admitted') for text in synonyms or []]
        texts += [(text, 'forbidden') for text in nogo or []]
        # The new model refuses a designation twice in one entry; the old
        # lists did not, so the first occurrence wins.
        seen = set()
        for text, status in texts:
            text = (text or '').strip()
            if not text or text.casefold() in seen:
                continue
            seen.add(text.casefold())
            rows.append({
                'id': uuid.uuid4(),
                'term_entry_id': entry_id,
                'position': len(seen) - 1,
                'text': text,
                'usage_status': status,
            })
    _refuse_unmigratable(rows, blank_terms)

    op.create_table(
        'designations',
        sa.Column('id', sa.Uuid(), nullable=False),
        sa.Column('term_entry_id', sa.Uuid(), nullable=False),
        sa.Column('position', sa.Integer(), nullable=False),
        sa.Column('text', sa.String(length=500), nullable=False),
        sa.Column('usage_status', _enum('usage_status', 'preferred', 'admitted', 'deprecated', 'forbidden'), nullable=False),
        sa.Column('usage_note', sa.Text(), nullable=True),
        sa.Column('term_type', _enum('term_type', 'full_form', 'abbreviation', 'acronym', 'short_form'), nullable=True),
        sa.Column('part_of_speech', _enum('part_of_speech', 'noun', 'verb', 'adjective', 'adverb', 'other'), nullable=True),
        sa.Column('gender', _enum('grammatical_gender', 'masculine', 'feminine', 'neuter', 'common'), nullable=True),
        sa.Column('number', _enum('grammatical_number', 'singular', 'plural'), nullable=True),
        sa.Column('source', sa.Text(), nullable=True),
        sa.ForeignKeyConstraint(['term_entry_id'], ['term_entries.id'], name=op.f('fk_designations_term_entry_id_term_entries'), ondelete='CASCADE'),
        sa.PrimaryKeyConstraint('id', name=op.f('pk_designations')),
    )
    with op.batch_alter_table('designations', schema=None) as batch_op:
        batch_op.create_index('ix_designations_term_entry_id', ['term_entry_id'], unique=False)

    # Drop the columns before inserting: on SQLite, batch mode rebuilds
    # term_entries by dropping the old table, and with foreign keys on that
    # drop cascades into designations — rows inserted first would vanish.
    with op.batch_alter_table('term_entries', schema=None) as batch_op:
        batch_op.drop_column('synonyms')
        batch_op.drop_column('nogo_alternatives')

    if rows:
        op.bulk_insert(_designations, rows)


def downgrade() -> None:
    # Back into the two lists. The old model has no place for deprecated
    # designations; "do not use" is closest to a NoGo alternative. Notes,
    # grammar, and sources are lost — the old model cannot hold them.
    term_entries_after = sa.table(
        'term_entries',
        sa.column('id', sa.Uuid()),
        sa.column('synonyms', sa.JSON()),
        sa.column('nogo_alternatives', sa.JSON()),
    )
    connection = op.get_bind()
    lists: dict = {}
    for entry_id, text, status in connection.execute(
        sa.select(_designations.c.term_entry_id, _designations.c.text, _designations.c.usage_status)
        .order_by(_designations.c.term_entry_id, _designations.c.position)
    ):
        synonyms, nogo = lists.setdefault(entry_id, ([], []))
        if status == 'admitted':
            synonyms.append(text)
        elif status in ('forbidden', 'deprecated'):
            nogo.append(text)

    # Read before rebuilding term_entries, for the same cascade reason as in
    # upgrade(): the rebuild would delete the designations first.
    with op.batch_alter_table('term_entries', schema=None) as batch_op:
        batch_op.add_column(sa.Column('synonyms', sa.JSON(), server_default='[]', nullable=False))
        batch_op.add_column(sa.Column('nogo_alternatives', sa.JSON(), server_default='[]', nullable=False))

    for entry_id, (synonyms, nogo) in lists.items():
        connection.execute(
            term_entries_after.update()
            .where(term_entries_after.c.id == entry_id)
            .values(synonyms=synonyms, nogo_alternatives=nogo)
        )

    with op.batch_alter_table('designations', schema=None) as batch_op:
        batch_op.drop_index('ix_designations_term_entry_id')
    op.drop_table('designations')
