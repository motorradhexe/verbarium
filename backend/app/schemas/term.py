"""Term entry request and response shapes."""

import uuid

from pydantic import BaseModel, ConfigDict, Field, field_validator

from app.models.enums import (
    EntryOrigin,
    GrammaticalGender,
    GrammaticalNumber,
    PartOfSpeech,
    TermStatus,
    TermType,
    UsageStatus,
)
from app.schemas.common import UtcDatetime, VersionedUpdate
from app.services.workflow import Action


class DesignationIn(BaseModel):
    """One designation as a client sends it. → D20"""

    text: str = Field(min_length=1, max_length=500)
    usage_status: UsageStatus
    usage_note: str | None = None
    term_type: TermType | None = None
    part_of_speech: PartOfSpeech | None = None
    gender: GrammaticalGender | None = None
    number: GrammaticalNumber | None = None
    source: str | None = None

    @field_validator("text")
    @classmethod
    def _strip(cls, value: str) -> str:
        value = value.strip()
        if not value:
            raise ValueError("must not be blank")
        return value


def _check_designations(value: list[DesignationIn]) -> list[DesignationIn]:
    """Exactly one preferred designation, and no designation twice."""
    preferred = [item for item in value if item.usage_status is UsageStatus.PREFERRED]
    if len(preferred) != 1:
        raise ValueError("exactly one designation must be preferred")

    seen: set[str] = set()
    for item in value:
        key = item.text.casefold()
        if key in seen:
            raise ValueError(f"'{item.text}' appears more than once")
        seen.add(key)
    return value


class DesignationRead(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: uuid.UUID
    text: str
    usage_status: UsageStatus
    usage_note: str | None
    term_type: TermType | None
    part_of_speech: PartOfSpeech | None
    gender: GrammaticalGender | None
    number: GrammaticalNumber | None
    source: str | None


class TermEntryCreate(BaseModel):
    language_code: str = Field(min_length=2, max_length=2)
    #: The preferred term, permitted synonyms, and forbidden variants, each
    #: with its own data. Exactly one preferred. → D20
    designations: list[DesignationIn] = Field(min_length=1)
    #: Optional here, required to reach Approved. → D5
    definition: str | None = None
    context_example: str | None = None
    source: str | None = None
    notes: str | None = None
    origin: EntryOrigin = EntryOrigin.MANUAL

    @field_validator("language_code")
    @classmethod
    def _lowercase(cls, value: str) -> str:
        """Here, so that "de" and "DE" count as the same language when a
        concept is checked for one entry per language."""
        return value.lower()

    @field_validator("designations")
    @classmethod
    def _designations(cls, value: list[DesignationIn]) -> list[DesignationIn]:
        return _check_designations(value)


class TermEntryUpdate(VersionedUpdate):
    """Every field optional except the version; only what is sent gets changed.

    Status is not among them — it moves through the transition endpoint, so
    the workflow rules cannot be bypassed by a plain update.
    """

    #: Replaces the whole list when sent. → D20
    designations: list[DesignationIn] | None = Field(default=None, min_length=1)
    definition: str | None = None
    context_example: str | None = None
    source: str | None = None
    notes: str | None = None

    @field_validator("designations")
    @classmethod
    def _designations(cls, value: list[DesignationIn] | None) -> list[DesignationIn] | None:
        return None if value is None else _check_designations(value)


class TermEntryRead(BaseModel):
    """A term entry as the API returns it.

    One schema for every role, with `notes` blanked out below the editorial
    roles rather than dropped: the response shape then matches what OpenAPI
    documents, and a null tells a viewer nothing about whether remarks exist.
    → D18
    """

    model_config = ConfigDict(from_attributes=True)

    id: uuid.UUID
    concept_id: uuid.UUID
    language_code: str
    #: The preferred designation's text, for display and sorting.
    term: str
    designations: list[DesignationRead]
    definition: str | None
    context_example: str | None
    source: str | None
    status: TermStatus
    origin: EntryOrigin
    assignee_id: uuid.UUID | None
    created_by_id: uuid.UUID
    #: Internal remarks. Null for anyone below the editorial roles. → D18
    notes: str | None
    created_at: UtcDatetime
    updated_at: UtcDatetime
    version: int


class TransitionRequest(BaseModel):
    #: The version the decision is based on; 409 if it has moved on. → D4
    version: int
    action: Action
    #: Required for the two negative outcomes. → D6
    comment: str | None = None


class AssignRequest(BaseModel):
    """Null clears the assignment; omitting the field is not the same thing."""

    assignee_id: uuid.UUID | None


class ReviewCommentRead(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: uuid.UUID
    term_entry_id: uuid.UUID
    author_id: uuid.UUID
    #: A review is a conversation; the name says who to talk to. The account
    #: list itself stays with the admins.
    author_name: str
    body: str
    transition: str | None
    created_at: UtcDatetime


class ChangeHistoryRead(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: uuid.UUID
    field: str
    old_value: str | None
    new_value: str | None
    changed_by_id: uuid.UUID
    changed_by_name: str
    changed_at: UtcDatetime


class SimilarDesignation(BaseModel):
    """An existing designation resembling what is being typed. → D12"""

    term_entry_id: uuid.UUID
    concept_id: uuid.UUID
    language_code: str
    #: The entry's preferred term, to name the concept.
    term: str
    #: The designation that matched, and how it may be used.
    matched: str
    usage_status: UsageStatus
    status: TermStatus
