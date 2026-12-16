"""concept_domains: deleting a domain still in use is refused (RESTRICT)

The domain service checks for concepts before deleting a domain, but a
concept could be filed under it between that check and the delete. With
ON DELETE CASCADE the delete would then quietly remove the classification;
RESTRICT makes the database refuse it instead.

Revision ID: cd684d600a14
Revises: 1ce6c38456da
Create Date: 2026-12-16 09:40:00.000000

"""
from typing import Sequence, Union

from alembic import op

# revision identifiers, used by Alembic.
revision: str = 'cd684d600a14'
down_revision: Union[str, Sequence[str], None] = '1ce6c38456da'
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None

FK = 'fk_concept_domains_domain_id_domains'


def _domain_fk(ondelete: str) -> None:
    with op.batch_alter_table('concept_domains', schema=None) as batch_op:
        batch_op.drop_constraint(FK, type_='foreignkey')
        batch_op.create_foreign_key(FK, 'domains', ['domain_id'], ['id'], ondelete=ondelete)


def upgrade() -> None:
    _domain_fk('RESTRICT')


def downgrade() -> None:
    _domain_fk('CASCADE')
