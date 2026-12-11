"""Term entry operations."""

import uuid

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.core.text import build_search_text
from app.models.concept import Concept
from app.models.enums import HistoryEntityType, TermStatus, UsageStatus
from app.models.history import ReviewComment
from app.models.term import Designation, TermEntry
from app.models.user import User
from app.models.workspace import Language
from app.schemas.term import DesignationIn, TermEntryCreate, TermEntryUpdate
from app.services import history, workflow

#: Fields the change history tracks on a term entry.
TRACKED_FIELDS = [
    "designations",
    "definition",
    "context_example",
    "source",
    "notes",
    "status",
    "assignee_id",
]


class UnknownLanguage(Exception):
    """The language is not configured for this workspace. → D14"""


class LanguageAlreadyPresent(Exception):
    """The concept already holds an entry in this language."""


class UnknownAssignee(Exception):
    pass


def _refresh_derived(entry: TermEntry) -> None:
    """Recompute the columns derived from the designations. → D16, D20"""
    entry.term = next(
        item.text for item in entry.designations if item.usage_status is UsageStatus.PREFERRED
    )
    entry.search_text = build_search_text(
        [item.text for item in entry.designations], entry.definition
    )


def _build_designations(items: list[DesignationIn]) -> list[Designation]:
    """Rows for the designations a client sent, preferred first.

    The request schema has already checked there is exactly one preferred
    designation and no duplicate.
    """
    ordered = sorted(items, key=lambda item: item.usage_status is not UsageStatus.PREFERRED)
    return [
        Designation(position=position, **item.model_dump())
        for position, item in enumerate(ordered)
    ]


def get_term(db: Session, term_id: uuid.UUID) -> TermEntry | None:
    return db.get(TermEntry, term_id)


def create_term(
    db: Session, concept: Concept, request: TermEntryCreate, user: User, *, commit: bool = True
) -> TermEntry:
    """Add one language's entry to a concept.

    Starts as Draft regardless of who creates it — reaching any further status
    goes through the workflow, so nothing skips review by being created that
    way.
    """
    language = db.get(Language, request.language_code.lower())
    if language is None:
        raise UnknownLanguage(request.language_code)

    already_there = db.scalar(
        select(TermEntry).where(
            TermEntry.concept_id == concept.id,
            TermEntry.language_code == language.code,
        )
    )
    if already_there is not None:
        raise LanguageAlreadyPresent(language.code)

    entry = TermEntry(
        concept_id=concept.id,
        language_code=language.code,
        definition=request.definition,
        designations=_build_designations(request.designations),
        context_example=request.context_example,
        source=request.source,
        notes=request.notes,
        origin=request.origin,
        status=TermStatus.DRAFT,
        created_by_id=user.id,
    )
    _refresh_derived(entry)
    db.add(entry)
    db.flush()

    history.record_creation(
        db, entity_type=HistoryEntityType.TERM_ENTRY, entity_id=entry.id, changed_by=user
    )

    if commit:
        db.commit()

    return entry


def update_term(db: Session, entry: TermEntry, request: TermEntryUpdate, user: User) -> TermEntry:
    """Apply the fields that were sent, recording each change.

    A substantive edit to an approved entry sends it back to Draft: an
    "Approved" badge has to mean somebody approved this wording, not an
    earlier one. → D19
    """
    history.check_version(entry, request.version)

    before = history.snapshot(entry, TRACKED_FIELDS)

    changes = request.model_dump(exclude_unset=True, exclude={"version", "designations"})
    changed = set(changes)
    for field, value in changes.items():
        setattr(entry, field, value)

    if request.designations is not None:
        # Replaced as a whole; the entry's version guards the list. Only a
        # change in wording or usage status counts towards re-approval —
        # correcting a note or the grammar does not. → D19, D20
        old_core = workflow.designation_core(entry.designations)
        entry.designations = _build_designations(request.designations)
        if workflow.designation_core(entry.designations) != old_core:
            changed.add("designations")

    if changes or request.designations is not None:
        _refresh_derived(entry)

    if workflow.needs_reapproval(entry, changed):
        entry.status = TermStatus.DRAFT

    after = history.snapshot(entry, TRACKED_FIELDS)
    history.record_changes(
        db,
        entity_type=HistoryEntityType.TERM_ENTRY,
        entity_id=entry.id,
        before=before,
        after=after,
        changed_by=user,
    )
    db.commit()

    return entry


def delete_term(db: Session, entry: TermEntry) -> None:
    db.delete(entry)
    db.commit()


def transition(
    db: Session, entry: TermEntry, action: workflow.Action, comment: str | None, user: User
) -> TermEntry:
    """Move an entry through the workflow, recording why. → D6

    Raises the workflow's own exceptions, which the route turns into status
    codes — the distinction between "wrong status", "wrong role", and
    "comment missing" is worth keeping.
    """
    rules = workflow.check(entry, action, user, comment)

    before = history.snapshot(entry, TRACKED_FIELDS)
    entry.status = rules.to_status

    if comment and comment.strip():
        db.add(
            ReviewComment(
                term_entry_id=entry.id,
                author_id=user.id,
                body=comment.strip(),
                transition=rules.records_as,
            )
        )

    history.record_changes(
        db,
        entity_type=HistoryEntityType.TERM_ENTRY,
        entity_id=entry.id,
        before=before,
        after=history.snapshot(entry, TRACKED_FIELDS),
        changed_by=user,
    )
    db.commit()

    return entry


def assign(db: Session, entry: TermEntry, assignee_id: uuid.UUID | None, user: User) -> TermEntry:
    """Claim an entry, hand it over, or release it. → D2"""
    if assignee_id is not None:
        assignee = db.get(User, assignee_id)
        if assignee is None or not assignee.is_active:
            raise UnknownAssignee(str(assignee_id))

    before = history.snapshot(entry, TRACKED_FIELDS)
    entry.assignee_id = assignee_id

    history.record_changes(
        db,
        entity_type=HistoryEntityType.TERM_ENTRY,
        entity_id=entry.id,
        before=before,
        after=history.snapshot(entry, TRACKED_FIELDS),
        changed_by=user,
    )
    db.commit()

    return entry


def comments_for(db: Session, entry: TermEntry) -> list[ReviewComment]:
    return list(
        db.scalars(
            select(ReviewComment)
            .where(ReviewComment.term_entry_id == entry.id)
            .order_by(ReviewComment.created_at.desc())
        )
    )
