"""Term entries — one per concept and language."""

import uuid
from datetime import datetime
from typing import TYPE_CHECKING

from sqlalchemy import (
    DateTime,
    ForeignKey,
    Index,
    Integer,
    String,
    Text,
    UniqueConstraint,
    Uuid,
)
from sqlalchemy.ext.mutable import MutableDict
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.db.base import Base, enum_column, json_type, utcnow, uuid_pk
from app.models.enums import (
    EntryOrigin,
    GrammaticalGender,
    GrammaticalNumber,
    PartOfSpeech,
    TermStatus,
    TermType,
    UsageStatus,
)

if TYPE_CHECKING:
    from app.models.concept import Concept
    from app.models.user import User


class TermEntry(Base):
    """One language's view of a concept, with its own review status.

    The review cycle runs per language: a reviewer who reads German can
    approve the German entry without vouching for the English one, and the
    concept shows the roll-up. → D1
    """

    __tablename__ = "term_entries"
    __table_args__ = (
        UniqueConstraint("concept_id", "language_code", name="one_entry_per_language"),
        # The review queue filters on these three.
        Index("ix_term_entries_status_language", "status", "language_code"),
        Index("ix_term_entries_assignee_id", "assignee_id"),
    )

    id: Mapped[uuid.UUID] = uuid_pk()
    concept_id: Mapped[uuid.UUID] = mapped_column(
        Uuid, ForeignKey("concepts.id", ondelete="CASCADE")
    )
    #: RESTRICT: a configured language that is still in use cannot be removed
    #: without dealing with its entries first. → D14
    language_code: Mapped[str] = mapped_column(
        String(2), ForeignKey("languages.code", ondelete="RESTRICT")
    )

    #: The preferred designation's text, copied from `designations` on every
    #: write. Kept as a column so the term list can sort and show it without
    #: loading every designation. → D20
    term: Mapped[str] = mapped_column(String(500))
    #: Nullable on purpose: required to reach Approved, not to create an entry,
    #: so quick proposals and AI candidates without a definition are possible.
    #: Enforced at the workflow transition, not by the column. → D5
    definition: Mapped[str | None] = mapped_column(Text, nullable=True)
    context_example: Mapped[str | None] = mapped_column(Text, nullable=True)
    source: Mapped[str | None] = mapped_column(Text, nullable=True)
    #: Internal remarks. Visibility is still open: under D10 every role can see
    #: entries in progress, which would expose these unless the API restricts
    #: the field to the editorial roles.
    notes: Mapped[str | None] = mapped_column(Text, nullable=True)

    #: Every designation and the definition, lowercased and with diacritics
    #: stripped. Maintained by the service layer on every write —
    #: searching inside a JSON column is not portable across the two
    #: backends. → D16
    search_text: Mapped[str] = mapped_column(Text, default="", server_default="")

    #: `term` normalised like `search_text`, so that alphabetical order
    #: ignores case and diacritics — and is the same on both backends, whose
    #: own collations differ. → D12
    term_sort: Mapped[str] = mapped_column(Text, default="", server_default="")

    status: Mapped[TermStatus] = mapped_column(
        enum_column(TermStatus, "term_status"), default=TermStatus.DRAFT
    )
    #: Who is handling this entry — without it the review queue is an
    #: undifferentiated pile. → D2
    assignee_id: Mapped[uuid.UUID | None] = mapped_column(
        Uuid, ForeignKey("users.id", ondelete="SET NULL"), nullable=True
    )
    #: Not a status, so an entry stays identifiable as an AI suggestion or an
    #: import after it moves through the workflow. → D3
    origin: Mapped[EntryOrigin] = mapped_column(
        enum_column(EntryOrigin, "entry_origin"), default=EntryOrigin.MANUAL
    )

    created_by_id: Mapped[uuid.UUID] = mapped_column(
        Uuid, ForeignKey("users.id", ondelete="RESTRICT")
    )
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow)
    updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), default=utcnow, onupdate=utcnow
    )
    version: Mapped[int] = mapped_column(Integer, nullable=False, default=1)
    custom_fields: Mapped[dict] = mapped_column(
        MutableDict.as_mutable(json_type()), default=dict, server_default="{}"
    )

    __mapper_args__ = {"version_id_col": version}

    concept: Mapped["Concept"] = relationship(back_populates="term_entries")
    assignee: Mapped["User | None"] = relationship(foreign_keys=[assignee_id])
    created_by: Mapped["User"] = relationship(foreign_keys=[created_by_id])
    designations: Mapped[list["Designation"]] = relationship(
        back_populates="term_entry",
        cascade="all, delete-orphan",
        order_by="Designation.position",
        lazy="selectin",
    )

    def __repr__(self) -> str:
        return f"<TermEntry {self.language_code}:{self.term} ({self.status})>"


class Designation(Base):
    """One way of naming the concept in this language, with its own data.

    Term autonomy: the preferred term, permitted synonyms, and forbidden
    variants are all designations, distinguished by `usage_status`. Each can
    carry a usage note, grammar, and source of its own — what a plain list of
    strings could not, and what TBX and TAG both expect. → D20
    """

    __tablename__ = "designations"
    __table_args__ = (Index("ix_designations_term_entry_id", "term_entry_id"),)

    id: Mapped[uuid.UUID] = uuid_pk()
    term_entry_id: Mapped[uuid.UUID] = mapped_column(
        Uuid, ForeignKey("term_entries.id", ondelete="CASCADE")
    )
    #: Display order within the entry; the preferred designation comes first.
    position: Mapped[int] = mapped_column(Integer, default=0)
    text: Mapped[str] = mapped_column(String(500))
    usage_status: Mapped[UsageStatus] = mapped_column(
        enum_column(UsageStatus, "usage_status")
    )
    #: Shown to everyone, unlike the entry's internal `notes`. → D18
    usage_note: Mapped[str | None] = mapped_column(Text, nullable=True)
    term_type: Mapped[TermType | None] = mapped_column(
        enum_column(TermType, "term_type"), nullable=True
    )
    part_of_speech: Mapped[PartOfSpeech | None] = mapped_column(
        enum_column(PartOfSpeech, "part_of_speech"), nullable=True
    )
    gender: Mapped[GrammaticalGender | None] = mapped_column(
        enum_column(GrammaticalGender, "grammatical_gender"), nullable=True
    )
    number: Mapped[GrammaticalNumber | None] = mapped_column(
        enum_column(GrammaticalNumber, "grammatical_number"), nullable=True
    )
    source: Mapped[str | None] = mapped_column(Text, nullable=True)

    term_entry: Mapped[TermEntry] = relationship(back_populates="designations")

    def __repr__(self) -> str:
        return f"<Designation {self.text} ({self.usage_status})>"
