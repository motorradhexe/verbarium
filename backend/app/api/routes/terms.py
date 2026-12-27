"""Term entries: editing, the workflow, assignment, history."""

import uuid
from typing import Annotated

from fastapi import APIRouter, Depends, HTTPException, Query, status

from app.api.deps import CurrentUser, DbSession, require_role
from app.api.presenters import present_term
from app.models.enums import HistoryEntityType, Role, TermStatus
from app.models.term import TermEntry
from app.models.user import User
from app.schemas.term import (
    AssignRequest,
    ChangeHistoryRead,
    ReviewCommentRead,
    ReviewQueuePage,
    SimilarDesignation,
    TermEntryRead,
    TermEntryUpdate,
    TransitionRequest,
)
from app.services import history as history_service
from app.services import terms as term_service
from app.services import workflow

router = APIRouter(prefix="/terms", tags=["terms"])

CanReview = Depends(require_role(Role.REVIEWER))
CanEdit = Depends(require_role(Role.EDITOR))
CanAdminister = Depends(require_role(Role.ADMIN))


def _load(db: DbSession, term_id: uuid.UUID) -> TermEntry:
    entry = term_service.get_term(db, term_id)
    if entry is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="No such term entry")
    return entry


def _may_edit(entry: TermEntry, user: User) -> bool:
    """Editors and above may edit anything.

    A Contributor may correct their own entry while it is still a Draft —
    otherwise submitting a proposal with a typo would be irreversible for the
    person who wrote it.
    """
    if user.role.can_act_as(Role.EDITOR):
        return True
    return entry.created_by_id == user.id and entry.status is TermStatus.DRAFT


@router.get(
    "/similar",
    response_model=list[SimilarDesignation],
    summary="Existing designations resembling a text — the duplicate hint",
)
def similar_terms(
    db: DbSession,
    _user: CurrentUser,
    text: Annotated[str, Query(max_length=500)],
    language: Annotated[str | None, Query(max_length=2)] = None,
    exclude_term_id: Annotated[
        uuid.UUID | None, Query(description="The entry being edited, so it does not match itself")
    ] = None,
) -> list[SimilarDesignation]:
    """Declared before `/{term_id}`, which would otherwise claim the path."""
    return [
        SimilarDesignation(
            term_entry_id=entry.id,
            concept_id=entry.concept_id,
            language_code=entry.language_code,
            term=entry.term,
            matched=item.text,
            usage_status=item.usage_status,
            status=entry.status,
        )
        for entry, item in term_service.find_similar(db, text, language, exclude_term_id)
    ]


@router.get(
    "/review-queue",
    response_model=ReviewQueuePage,
    summary="What the signed-in user's role can review now",
    dependencies=[CanReview],
)
def review_queue(
    db: DbSession,
    user: CurrentUser,
    scope: term_service.QueueScope = term_service.QueueScope.OPEN,
    limit: Annotated[int, Query(ge=1, le=200)] = 50,
    offset: Annotated[int, Query(ge=0)] = 0,
) -> ReviewQueuePage:
    """Defaults to unclaimed work plus the caller's own, oldest first. → D2, D12"""
    entries, total = term_service.review_queue(db, user, scope, limit=limit, offset=offset)
    return ReviewQueuePage(
        items=[present_term(entry, user) for entry in entries],
        total=total,
        limit=limit,
        offset=offset,
    )


@router.get("/{term_id}", response_model=TermEntryRead, summary="One term entry")
def read_term(term_id: uuid.UUID, db: DbSession, user: CurrentUser) -> TermEntryRead:
    return present_term(_load(db, term_id), user)


@router.patch("/{term_id}", response_model=TermEntryRead, summary="Update a term entry")
def update_term(
    term_id: uuid.UUID, request: TermEntryUpdate, db: DbSession, user: CurrentUser
) -> TermEntryRead:
    entry = _load(db, term_id)

    if not _may_edit(entry, user):
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Editing this entry requires the editor role or higher",
        )

    try:
        term_service.update_term(db, entry, request, user)
    except history_service.StaleVersion as conflict:
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail=(
                f"Someone else changed this entry — you edited version "
                f"{conflict.expected}, it is now at {conflict.actual}. "
                "Reload before saving."
            ),
        ) from None

    return present_term(entry, user)


@router.delete(
    "/{term_id}",
    status_code=status.HTTP_204_NO_CONTENT,
    summary="Delete a term entry",
    dependencies=[CanAdminister],
)
def delete_term(term_id: uuid.UUID, db: DbSession, user: CurrentUser) -> None:
    """Admin only, like deleting a concept; the history stays readable. → D7"""
    term_service.delete_term(db, _load(db, term_id), user)


@router.post(
    "/{term_id}/transition",
    response_model=TermEntryRead,
    summary="Move an entry through the workflow",
)
def transition_term(
    term_id: uuid.UUID, request: TransitionRequest, db: DbSession, user: CurrentUser
) -> TermEntryRead:
    entry = _load(db, term_id)

    try:
        term_service.transition(
            db, entry, request.action, request.comment, user, version=request.version
        )
    except history_service.StaleVersion as conflict:
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail=(
                f"This entry has changed — you were looking at version "
                f"{conflict.expected}, it is now at {conflict.actual}. "
                "Reload and check it before deciding."
            ),
        ) from None
    except workflow.TransitionForbidden as refusal:
        raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail=str(refusal)) from None
    except workflow.TransitionNotAllowed as refusal:
        raise HTTPException(status_code=status.HTTP_409_CONFLICT, detail=str(refusal)) from None
    except (workflow.CommentRequired, workflow.IncompleteEntry) as refusal:
        raise HTTPException(
            status_code=status.HTTP_422_UNPROCESSABLE_CONTENT, detail=str(refusal)
        ) from None

    return present_term(entry, user)


@router.post(
    "/{term_id}/assignee",
    response_model=TermEntryRead,
    summary="Claim, hand over, or release an entry",
    dependencies=[CanReview],
)
def assign_term(
    term_id: uuid.UUID, request: AssignRequest, db: DbSession, user: CurrentUser
) -> TermEntryRead:
    entry = _load(db, term_id)

    try:
        term_service.assign(db, entry, request.assignee_id, user)
    except term_service.UnknownAssignee as unknown:
        raise HTTPException(
            status_code=status.HTTP_422_UNPROCESSABLE_CONTENT,
            detail=f"No such active account: {unknown}",
        ) from None

    return present_term(entry, user)


@router.get(
    "/{term_id}/comments",
    response_model=list[ReviewCommentRead],
    summary="Review comments on this entry",
)
def term_comments(
    term_id: uuid.UUID, db: DbSession, _user: CurrentUser
) -> list[ReviewCommentRead]:
    return term_service.comments_for(db, _load(db, term_id))


@router.get(
    "/{term_id}/history",
    response_model=list[ChangeHistoryRead],
    summary="What changed on this entry",
    dependencies=[CanEdit],
)
def term_history(term_id: uuid.UUID, db: DbSession) -> list[ChangeHistoryRead]:
    """Also answers for a deleted entry, whose history outlives it. → D7"""
    changes = history_service.history_for(db, HistoryEntityType.TERM_ENTRY, term_id)
    if not changes:
        _load(db, term_id)  # 404 unless the entry exists
    return changes
