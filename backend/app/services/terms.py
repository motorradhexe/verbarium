"""Term entry operations."""

import uuid
from enum import StrEnum

from sqlalchemy import ColumnElement, func, or_, select
from sqlalchemy.orm import Session

from app.core.text import build_search_text, compact, normalise, resembles, search_words
from app.db.base import utcnow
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
        Designation(position=position, **item.model_dump()) for position, item in enumerate(ordered)
    ]


def _designation_data(items: list[Designation]) -> list[tuple]:
    """Everything stored about the designations, field by field — for
    deciding whether a sent list differs from the stored one. → D20"""
    return [
        (
            item.position,
            item.text,
            item.usage_status,
            item.usage_note,
            item.term_type,
            item.part_of_speech,
            item.gender,
            item.number,
            item.source,
        )
        for item in items
    ]


def mentions(alternatives: set[str]) -> ColumnElement[bool]:
    """Whether an entry's search text contains any of the spellings. → D16

    Also looks past hyphens in the stored text, so `Kaffeemühle` finds
    `Kaffee-Mühle`. Escaped, because `%` and `_` are ordinary characters to
    whoever types them.
    """
    unhyphenated = func.replace(TermEntry.search_text, "-", "")
    return or_(
        *(
            text.contains(word, autoescape=True)
            for word in sorted(alternatives)
            for text in (TermEntry.search_text, unhyphenated)
        )
    )


def get_term(db: Session, term_id: uuid.UUID) -> TermEntry | None:
    return db.get(TermEntry, term_id)


def create_term(
    db: Session,
    concept: Concept,
    request: TermEntryCreate,
    user: User,
    *,
    status: TermStatus = TermStatus.DRAFT,
    commit: bool = True,
) -> TermEntry:
    """Add one language's entry to a concept.

    Starts as Draft regardless of who creates it — reaching any further status
    goes through the workflow, so nothing skips review by being created that
    way. Only an import passes another `status`, after checking that it may.
    → D11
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
        status=status,
        created_by_id=user.id,
    )
    _refresh_derived(entry)
    db.add(entry)
    db.flush()

    history.record_creation(
        db, entity_type=HistoryEntityType.TERM_ENTRY, entity_id=entry.id, changed_by=user
    )
    history.record_changes(
        db,
        entity_type=HistoryEntityType.TERM_ENTRY,
        entity_id=entry.id,
        before={"status": TermStatus.DRAFT},
        after={"status": status},
        changed_by=user,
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

    # Only what actually differs counts: the editor sends every field, and an
    # unchanged definition must not undo an approval. → D19
    sent = request.model_dump(exclude_unset=True, exclude={"version", "designations"})
    changes = {field: value for field, value in sent.items() if getattr(entry, field) != value}
    changed = set(changes)
    for field, value in changes.items():
        setattr(entry, field, value)

    replaced = False
    if request.designations is not None:
        # Replaced as a whole, and only if anything differs field by field:
        # an identical list is left alone, so it neither churns rows nor
        # passes for a change. Only a change in wording or usage status
        # counts towards re-approval — correcting a note or the grammar does
        # not. → D19, D20
        sent = _build_designations(request.designations)
        if _designation_data(sent) != _designation_data(entry.designations):
            old_core = workflow.designation_core(entry.designations)
            entry.designations = sent
            replaced = True
            if workflow.designation_core(entry.designations) != old_core:
                changed.add("designations")

    if changes or replaced:
        _refresh_derived(entry)
        # A change only to the designations' grammar or notes leaves every
        # column of the entry as it was, so nothing would UPDATE the row and
        # its version would not move. Touching updated_at forces the UPDATE:
        # the version guards the edit, and date filters see it. → D4, D13
        entry.updated_at = utcnow()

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


def record_term_deletion(db: Session, entry: TermEntry, user: User) -> None:
    """Keep what the entry said, and who deleted it. → D7

    Not committed here, so the record and the deletion land together.
    """
    history.record_changes(
        db,
        entity_type=HistoryEntityType.TERM_ENTRY,
        entity_id=entry.id,
        before=history.snapshot(entry, ["concept_id", "language_code", *TRACKED_FIELDS]),
        after={},
        changed_by=user,
    )
    history.record_deletion(
        db, entity_type=HistoryEntityType.TERM_ENTRY, entity_id=entry.id, changed_by=user
    )


def delete_term(db: Session, entry: TermEntry, user: User) -> None:
    """Hard delete, Admin only. The change history survives. → D7"""
    record_term_deletion(db, entry, user)
    db.delete(entry)
    db.commit()


def transition(
    db: Session,
    entry: TermEntry,
    action: workflow.Action,
    comment: str | None,
    user: User,
    *,
    version: int,
) -> TermEntry:
    """Move an entry through the workflow, recording why. → D6

    Raises the workflow's own exceptions, which the route turns into status
    codes — the distinction between "wrong status", "wrong role", and
    "comment missing" is worth keeping.
    """
    # Nobody approves wording they have not seen: the entry may have been
    # edited since the reviewer loaded it. → D4
    history.check_version(entry, version)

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


class QueueScope(StrEnum):
    """Which part of the review queue to show. → D2, D12"""

    #: Unclaimed work plus what I claimed — the default, so parallel
    #: reviewers do not trip over each other's entries.
    OPEN = "open"
    MINE = "mine"
    ALL = "all"


def review_queue(db: Session, user: User, scope: QueueScope) -> list[TermEntry]:
    """Entries the user's role can act on now, oldest first. → D12"""
    statuses = workflow.reviewable_statuses(user.role)
    if not statuses:
        return []

    statement = select(TermEntry).where(TermEntry.status.in_(statuses))
    if scope is QueueScope.OPEN:
        statement = statement.where(
            or_(TermEntry.assignee_id.is_(None), TermEntry.assignee_id == user.id)
        )
    elif scope is QueueScope.MINE:
        statement = statement.where(TermEntry.assignee_id == user.id)

    return list(db.scalars(statement.order_by(TermEntry.updated_at.asc()).limit(200)))


#: Below this, "similar" matches almost everything.
SIMILAR_MIN_LENGTH = 3


def find_similar(
    db: Session,
    text: str,
    language: str | None = None,
    exclude_entry_id: uuid.UUID | None = None,
    limit: int = 10,
) -> list[tuple[TermEntry, Designation]]:
    """Existing designations that resemble `text` — the duplicate hint. → D12

    Includes entries in progress, since a duplicate in review is still a
    duplicate (D10). As tolerant as search (D16): case, diacritics, hyphens,
    and inflection do not matter, and either text may contain the other —
    "Espresso" warns about "Espresso doppio" and the other way round.

    Candidates come from the stored search text: an entry qualifies if it
    contains any word of the input. A text containing the input contains its
    words, and a shorter existing designation shows up when it is a whole word
    of the input ("Espresso" for "Espresso doppio"). One that is only part of
    a word is not found — the price of filtering in the database rather than
    scanning every entry. The exact containment check
    per designation follows here, since designation text is not stored
    normalised.
    """
    needle = compact(text)
    if len(needle) < SIMILAR_MIN_LENGTH:
        return []

    words = [
        spellings
        for spellings in search_words(text)
        if any(len(spelling) >= SIMILAR_MIN_LENGTH for spelling in spellings)
    ] or [{normalise(text.strip())}]
    # The closed compound as well: "Kaffee Mühle" may exist as "Kaffeemühle".
    statement = select(TermEntry).where(or_(*(mentions(word) for word in [*words, {needle}])))
    if language:
        statement = statement.where(TermEntry.language_code == language.lower())
    if exclude_entry_id is not None:
        statement = statement.where(TermEntry.id != exclude_entry_id)

    matches: list[tuple[TermEntry, Designation]] = []
    for entry in db.scalars(statement.order_by(TermEntry.term)):
        for item in entry.designations:
            if len(compact(item.text)) < SIMILAR_MIN_LENGTH:
                continue
            if resembles(text, item.text):
                matches.append((entry, item))
                break
        if len(matches) >= limit:
            break
    return matches
