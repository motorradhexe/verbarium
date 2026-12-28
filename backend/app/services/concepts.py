"""Concept operations, including the term list. → D12"""

import uuid
from dataclasses import dataclass, field
from datetime import UTC, date, datetime, time, timedelta
from enum import StrEnum

from sqlalchemy import and_, case, collate, func, or_, select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session, aliased, selectinload

from app.core.text import search_words
from app.db.base import utcnow
from app.models.concept import Concept, Domain, concept_domains
from app.models.enums import ConceptLifecycle, HistoryEntityType, TermStatus
from app.models.term import TermEntry
from app.models.user import User
from app.models.workspace import Language
from app.schemas.concept import ConceptCreate, ConceptUpdate
from app.services import history, terms

TRACKED_FIELDS = ["lifecycle", "superseded_by_id"]


class DateField(StrEnum):
    """Which date the term list's date range applies to. → D13"""

    CHANGED = "changed"
    CREATED = "created"


class SortField(StrEnum):
    """What the term list is ordered by. → D12"""

    CHANGED = "changed"
    TERM = "term"


class SortOrder(StrEnum):
    ASC = "asc"
    DESC = "desc"


class UnknownDomain(Exception):
    pass


class UnknownSuccessor(Exception):
    pass


class SuccessorCycle(Exception):
    """The successor leads back to the concept being retired. → D7"""


class SuccessorMustDiffer(Exception):
    """A concept cannot supersede itself. → D7"""


@dataclass
class ConceptFilters:
    """What the term list can be narrowed by. → D12"""

    #: Free text over all designations and the definition. → D16
    query: str | None = None
    #: Only concepts that have an entry in this language.
    language: str | None = None
    #: Only concepts that *lack* an entry in this language — the gap filter.
    #: Ordinary filters work on what exists; the common management question is
    #: about what does not.
    missing_language: str | None = None
    #: Any entry in one of these statuses.
    statuses: list[TermStatus] = field(default_factory=list)
    domain_ids: list[uuid.UUID] = field(default_factory=list)
    assignee_id: uuid.UUID | None = None
    #: Entries this user created — "my proposals". → D12
    created_by_id: uuid.UUID | None = None
    lifecycle: ConceptLifecycle | None = None
    #: Whether the date range applies to creation or to the last change. → D13
    date_field: DateField = DateField.CHANGED
    #: Inclusive whole days, UTC.
    date_from: date | None = None
    date_to: date | None = None
    sort: SortField = SortField.CHANGED
    #: The language whose terms `SortField.TERM` compares; the workspace's
    #: first language if not given.
    sort_language: str | None = None
    #: Newest first or A to Z if not given.
    order: SortOrder | None = None
    limit: int = 50
    offset: int = 0


def _with_relations(statement):
    return statement.options(
        selectinload(Concept.domains), selectinload(Concept.term_entries)
    )


def get_concept(db: Session, concept_id: uuid.UUID) -> Concept | None:
    return db.scalar(_with_relations(select(Concept).where(Concept.id == concept_id)))


def _resolve_domains(db: Session, domain_ids: list[uuid.UUID]) -> list[Domain]:
    if not domain_ids:
        return []

    found = list(db.scalars(select(Domain).where(Domain.id.in_(domain_ids))))
    if len(found) != len(set(domain_ids)):
        missing = set(domain_ids) - {domain.id for domain in found}
        raise UnknownDomain(", ".join(str(identifier) for identifier in sorted(missing, key=str)))

    return found


def create_concept(db: Session, request: ConceptCreate, user: User) -> Concept:
    """Create a concept together with any entries supplied.

    One transaction: a concept that exists while its first entry failed
    validation is not a state worth leaving behind.
    """
    try:
        concept = Concept(created_by_id=user.id)
        concept.domains = _resolve_domains(db, request.domain_ids)
        db.add(concept)
        db.flush()

        history.record_creation(
            db, entity_type=HistoryEntityType.CONCEPT, entity_id=concept.id, changed_by=user
        )

        for entry in request.terms:
            terms.create_term(db, concept, entry, user, commit=False)

        db.commit()
    except Exception:
        # Explicit, rather than relying on the request's session being
        # discarded: a rejected entry must not leave a bare concept behind,
        # and the guarantee should not depend on who owns the session.
        db.rollback()
        raise

    return concept


def update_concept(db: Session, concept: Concept, request: ConceptUpdate, user: User) -> Concept:
    history.check_version(concept, request.version)

    before = history.snapshot(concept, TRACKED_FIELDS)
    domains_before = sorted(domain.name for domain in concept.domains)

    if request.domain_ids is not None:
        concept.domains = _resolve_domains(db, request.domain_ids)

    domains_after = sorted(domain.name for domain in concept.domains)
    if domains_before != domains_after:
        # Touch the concept so the row itself is updated. Changing domains
        # only writes the association table, which leaves `version` and
        # `updated_at` untouched — and an optimistic lock that never advances
        # is no lock at all.
        concept.updated_at = utcnow()

        history.record_changes(
            db,
            entity_type=HistoryEntityType.CONCEPT,
            entity_id=concept.id,
            before={"domains": domains_before},
            after={"domains": domains_after},
            changed_by=user,
        )

    history.record_changes(
        db,
        entity_type=HistoryEntityType.CONCEPT,
        entity_id=concept.id,
        before=before,
        after=history.snapshot(concept, TRACKED_FIELDS),
        changed_by=user,
    )
    db.commit()

    return concept


def _leads_to(db: Session, start: Concept, target_id: uuid.UUID) -> bool:
    """Whether following successors from `start` arrives at `target_id`."""
    seen: set[uuid.UUID] = set()
    current: Concept | None = start
    while current is not None and current.id not in seen:
        if current.id == target_id:
            return True
        seen.add(current.id)
        next_id = current.superseded_by_id
        current = db.get(Concept, next_id) if next_id is not None else None
    return False


def deprecate(
    db: Session, concept: Concept, successor_id: uuid.UUID | None, user: User
) -> Concept:
    """Retire a concept, optionally pointing readers at its successor. → D7

    Deprecation is not a review status: the entries keep whatever status they
    had, and stay findable so that someone searching the old term is led to
    the new one instead of finding nothing.
    """
    if successor_id is not None:
        if successor_id == concept.id:
            raise SuccessorMustDiffer
        successor = db.get(Concept, successor_id)
        if successor is None:
            raise UnknownSuccessor(str(successor_id))
        # Readers follow successors to the term that is valid now; a circle
        # would never get them there.
        if _leads_to(db, successor, concept.id):
            raise SuccessorCycle

    before = history.snapshot(concept, TRACKED_FIELDS)
    concept.lifecycle = ConceptLifecycle.DEPRECATED
    concept.superseded_by_id = successor_id

    history.record_changes(
        db,
        entity_type=HistoryEntityType.CONCEPT,
        entity_id=concept.id,
        before=before,
        after=history.snapshot(concept, TRACKED_FIELDS),
        changed_by=user,
    )
    db.commit()

    return concept


def reactivate(db: Session, concept: Concept, user: User) -> Concept:
    before = history.snapshot(concept, TRACKED_FIELDS)
    concept.lifecycle = ConceptLifecycle.ACTIVE
    # The check constraint only permits a successor on a deprecated concept.
    concept.superseded_by_id = None

    history.record_changes(
        db,
        entity_type=HistoryEntityType.CONCEPT,
        entity_id=concept.id,
        before=before,
        after=history.snapshot(concept, TRACKED_FIELDS),
        changed_by=user,
    )
    db.commit()

    return concept


def delete_concept(db: Session, concept: Concept, user: User) -> None:
    """Hard delete, Admin only.

    The change history survives: its rows carry no foreign key to the entity
    precisely so that they outlive it. What the entries said is recorded
    before they go. → D7
    """
    for entry in concept.term_entries:
        terms.record_term_deletion(db, entry, user)
    history.record_deletion(
        db, entity_type=HistoryEntityType.CONCEPT, entity_id=concept.id, changed_by=user
    )
    db.delete(concept)
    db.commit()


def _day_bounds(filters: ConceptFilters) -> tuple[datetime | None, datetime | None]:
    """The range as UTC instants: from the start of the first day to the start
    of the day after the last, so `date_to` includes its whole day."""
    start = (
        datetime.combine(filters.date_from, time.min, tzinfo=UTC)
        if filters.date_from
        else None
    )
    # The last representable day has no day after it: no upper bound then.
    end = (
        datetime.combine(filters.date_to + timedelta(days=1), time.min, tzinfo=UTC)
        if filters.date_to and filters.date_to < date.max
        else None
    )
    return start, end


def _within(column, start: datetime | None, end: datetime | None) -> list:
    conditions = []
    if start is not None:
        conditions.append(column >= start)
    if end is not None:
        conditions.append(column < end)
    return conditions


def _apply_date_range(statement, filters: ConceptFilters):
    """Created or changed within the range. → D13

    "Changed" counts the concept and any of its entries: editing a German
    definition is a change to the concept as far as anyone browsing is
    concerned, but it does not touch the concept row.
    """
    start, end = _day_bounds(filters)
    if start is None and end is None:
        return statement

    if filters.date_field is DateField.CREATED:
        return statement.where(*_within(Concept.created_at, start, end))

    return statement.where(
        or_(
            and_(*_within(Concept.updated_at, start, end)),
            Concept.term_entries.any(and_(*_within(TermEntry.updated_at, start, end))),
        )
    )


def _apply_filters(statement, filters: ConceptFilters):
    if filters.lifecycle is not None:
        statement = statement.where(Concept.lifecycle == filters.lifecycle)

    if filters.domain_ids:
        statement = statement.where(
            Concept.domains.any(Domain.id.in_(filters.domain_ids))
        )

    entry_conditions = []
    if filters.language:
        entry_conditions.append(TermEntry.language_code == filters.language.lower())
    if filters.statuses:
        entry_conditions.append(TermEntry.status.in_(filters.statuses))
    if filters.assignee_id is not None:
        entry_conditions.append(TermEntry.assignee_id == filters.assignee_id)
    if filters.created_by_id is not None:
        entry_conditions.append(TermEntry.created_by_id == filters.created_by_id)
    if filters.query:
        # Both sides normalised, so `Grosse` finds `Große`. Every word has to
        # occur, in any order. `autoescape`, because `_` and `%` in a query
        # are characters to find, not wildcards. → D16
        entry_conditions.extend(
            TermEntry.search_text.contains(word, autoescape=True)
            for word in search_words(filters.query)
        )

    if entry_conditions:
        statement = statement.where(Concept.term_entries.any(and_(*entry_conditions)))

    statement = _apply_date_range(statement, filters)

    if filters.missing_language:
        statement = statement.where(
            ~Concept.term_entries.any(
                TermEntry.language_code == filters.missing_language.lower()
            )
        )

    return statement


def _apply_sort(db: Session, statement, filters: ConceptFilters):
    """Order the list. The id comes last, so that rows with equal keys keep
    their place from one page to the next."""
    if filters.sort is SortField.TERM:
        language = filters.sort_language or db.scalar(
            select(Language.code).order_by(Language.position).limit(1)
        )
        entry = aliased(TermEntry)
        # At most one entry per language, so the join adds no rows.
        statement = statement.outerjoin(
            entry,
            and_(entry.concept_id == Concept.id, entry.language_code == (language or "").lower()),
        )
        key = entry.term_sort
        if db.get_bind().dialect.name == "postgresql":
            # Compare plain code points, as SQLite does. The key is already
            # normalised; a locale would order it differently per server.
            key = collate(key, "C")
        descending = filters.order is SortOrder.DESC
        # Gaps go last in either direction: there is nothing to compare.
        missing_last = case((entry.id.is_(None), 1), else_=0)
        return statement.order_by(missing_last, key.desc() if descending else key.asc(), Concept.id)

    # A change to an entry is a change to the concept, as for the date
    # filter. → D13
    entry_changed = (
        select(func.max(TermEntry.updated_at))
        .where(TermEntry.concept_id == Concept.id)
        .correlate(Concept)
        .scalar_subquery()
    )
    changed = case((entry_changed > Concept.updated_at, entry_changed), else_=Concept.updated_at)
    ascending = filters.order is SortOrder.ASC
    return statement.order_by(changed.asc() if ascending else changed.desc(), Concept.id)


def list_concepts(db: Session, filters: ConceptFilters) -> tuple[list[Concept], int]:
    """One page of the term list, plus the total for the pager."""
    total = db.scalar(_apply_filters(select(func.count(Concept.id)), filters)) or 0

    statement = _apply_filters(select(Concept), filters)
    statement = (
        _with_relations(_apply_sort(db, statement, filters))
        .limit(filters.limit)
        .offset(filters.offset)
    )

    return list(db.scalars(statement)), total


def list_domains(db: Session) -> list[Domain]:
    return list(db.scalars(select(Domain).order_by(Domain.name)))


def create_domain(db: Session, name: str) -> Domain:
    domain = Domain(name=name.strip())
    db.add(domain)
    db.commit()
    return domain


class DomainInUse(Exception):
    """A domain cannot be deleted while concepts are filed under it."""

    def __init__(self, concepts: int) -> None:
        super().__init__(concepts)
        self.concepts = concepts


def rename_domain(db: Session, domain: Domain, name: str) -> Domain:
    """Raises IntegrityError when the name is taken; the caller rolls back."""
    domain.name = name.strip()
    db.commit()
    return domain


def _concepts_filed_under(db: Session, domain_id) -> int:
    return db.scalar(
        select(func.count())
        .select_from(concept_domains)
        .where(concept_domains.c.domain_id == domain_id)
    )


def delete_domain(db: Session, domain: Domain) -> None:
    """Refuses while concepts use the domain: deleting it would silently
    remove their classification.

    The count gives a helpful message; the foreign key's RESTRICT is what
    makes the refusal hold when a concept is filed under the domain between
    the count and the delete.
    """
    in_use = _concepts_filed_under(db, domain.id)
    if in_use:
        raise DomainInUse(in_use)
    domain_id = domain.id
    try:
        db.delete(domain)
        db.commit()
    except IntegrityError:
        db.rollback()
        raise DomainInUse(max(1, _concepts_filed_under(db, domain_id))) from None
