"""Importing terminology from CSV. → D11

Reads the whole file before writing anything: every problem is reported at
once, and what is written goes into one transaction. An import only adds
concepts. It never changes existing ones, so running it twice does no harm.
"""

import csv
import io
import uuid
from dataclasses import dataclass, field
from enum import StrEnum

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.models.concept import Domain
from app.models.enums import EntryOrigin, TermStatus, UsageStatus
from app.models.term import TermEntry
from app.models.user import User
from app.models.workspace import Language
from app.schemas.term import DesignationIn, TermEntryCreate
from app.services import concepts
from app.services.csv_format import (
    ENTRY_FIELDS,
    ENUM_FIELDS,
    LIST_FIELDS,
    Target,
    guess_target,
    parse_enum,
    parse_target,
    split_list,
    unescape_cell,
)

MAX_TERM_LENGTH = 500
MAX_DOMAIN_LENGTH = 100


class TargetStatus(StrEnum):
    """Where imported entries enter the workflow. Chosen per run. → D11"""

    DRAFT = "draft"
    #: Queue for review.
    PROPOSED = "proposed"
    #: Adopt as approved, for a glossary that was already agreed on.
    APPROVED = "approved"


class Problem(StrEnum):
    """The file as a whole cannot be imported this way."""

    UNREADABLE = "unreadable"
    EMPTY = "empty"
    NO_TERM_COLUMN = "no_term_column"
    NO_LANGUAGE = "no_language"
    TARGET_TWICE = "target_twice"


class ErrorCode(StrEnum):
    UNKNOWN_LANGUAGE = "unknown_language"
    MISSING_LANGUAGE = "missing_language"
    MISSING_TERM = "missing_term"
    MISSING_PREFERRED = "missing_preferred"
    SEVERAL_PREFERRED = "several_preferred"
    DUPLICATE_DESIGNATION = "duplicate_designation"
    INVALID_VALUE = "invalid_value"
    CONFLICTING_VALUE = "conflicting_value"
    TOO_LONG = "too_long"


_DETAILS = {
    ErrorCode.UNKNOWN_LANGUAGE: "'{value}' is not a configured content language",
    ErrorCode.MISSING_LANGUAGE: "The row does not say which language it is in",
    ErrorCode.MISSING_TERM: "There is no term, only '{value}'",
    ErrorCode.MISSING_PREFERRED: "No designation is preferred ('{value}')",
    ErrorCode.SEVERAL_PREFERRED: "More than one designation is preferred ('{value}')",
    ErrorCode.DUPLICATE_DESIGNATION: "'{value}' appears more than once",
    ErrorCode.INVALID_VALUE: "'{value}' is not a valid value for this column",
    ErrorCode.CONFLICTING_VALUE: "Rows of the same concept contradict each other: '{value}'",
    ErrorCode.TOO_LONG: "'{value}' is too long",
}


class InvalidMapping(Exception):
    """The client's column mapping does not fit the file or the workspace."""


@dataclass
class Column:
    header: str
    target: Target | None
    #: The first values found, so a person can recognise the column.
    samples: list[str]


@dataclass(frozen=True)
class RowError:
    #: As a spreadsheet numbers it: the header is row 1.
    row: int
    code: ErrorCode
    value: str
    #: The column concerned, if it is about one.
    column: str | None = None

    @property
    def detail(self) -> str:
        return _DETAILS[self.code].format(value=self.value)


@dataclass(frozen=True)
class Duplicate:
    row: int
    language_code: str
    term: str
    #: None when the first occurrence is in the same file.
    concept_id: uuid.UUID | None


@dataclass
class _EntryDraft:
    row: int
    values: dict[str, str] = field(default_factory=dict)
    designations: list[DesignationIn] = field(default_factory=list)


@dataclass
class _ConceptDraft:
    row: int
    domains: list[str] = field(default_factory=list)
    entries: dict[str, _EntryDraft] = field(default_factory=dict)
    errors: list[RowError] = field(default_factory=list)


@dataclass
class Plan:
    """What an import would do. Building one writes nothing."""

    columns: list[Column] = field(default_factory=list)
    problem: Problem | None = None
    concepts: list[_ConceptDraft] = field(default_factory=list)
    errors: list[RowError] = field(default_factory=list)
    duplicates: list[Duplicate] = field(default_factory=list)
    new_domains: list[str] = field(default_factory=list)
    #: Meant to be approved, but without the definition that takes. → D5
    held_back: int = 0

    @property
    def entry_count(self) -> int:
        return sum(len(concept.entries) for concept in self.concepts)


def _read(content: str) -> list[list[str]]:
    content = content.removeprefix("\ufeff")
    # The header decides on the delimiter: it is the one line certain not to
    # hold running text full of commas.
    header = content.lstrip("\r\n").splitlines()[0] if content.strip() else ""
    delimiter = max(",;\t", key=header.count)
    reader = csv.reader(io.StringIO(content, newline=""), delimiter=delimiter)
    return [[unescape_cell(cell.strip()) for cell in row] for row in reader]


def _map_columns(
    headers: list[str], mapping: list[str | None] | None, languages: dict[str, str]
) -> list[Target | None]:
    if mapping is None:
        guessed: list[Target | None] = []
        for header in headers:
            target = guess_target(header, languages)
            # Two columns cannot fill the same field; the first one wins.
            guessed.append(target if target not in guessed else None)
        return guessed

    if len(mapping) != len(headers):
        raise InvalidMapping(
            f"The mapping names {len(mapping)} columns, the file has {len(headers)}"
        )
    targets: list[Target | None] = []
    for value in mapping:
        target = parse_target(value) if value else None
        if value and target is None:
            raise InvalidMapping(f"'{value}' is not a field")
        if target and target.language and target.language not in languages:
            raise InvalidMapping(f"{target.language} is not a configured content language")
        targets.append(target)
    return targets


def _find_problem(targets: list[Target | None], default_language: str | None) -> Problem | None:
    used = [target for target in targets if target]
    if len(used) != len(set(used)):
        return Problem.TARGET_TWICE
    if not any(target.field == "term" for target in used):
        return Problem.NO_TERM_COLUMN
    needs_language = any(
        target.language is None and target.field not in ("concept", "domains", "language")
        for target in used
    )
    if needs_language and default_language is None and Target("language") not in used:
        return Problem.NO_LANGUAGE
    return None


def _read_language_cells(
    concept: _ConceptDraft, row: int, language: str, cells: dict[str, str]
) -> None:
    """Add what one row says about one language."""

    def fail(code: ErrorCode, value: str, column: str | None = None) -> None:
        concept.errors.append(RowError(row, code, value[:80], column))

    entry = concept.entries.setdefault(language, _EntryDraft(row))

    for name in ENTRY_FIELDS:
        value = cells.get(name)
        if not value:
            continue
        if entry.values.setdefault(name, value) != value:
            fail(ErrorCode.CONFLICTING_VALUE, value, name)

    grammar: dict[str, str] = {}
    for name in ENUM_FIELDS:
        if value := cells.get(name):
            parsed = parse_enum(name, value)
            if parsed is None:
                fail(ErrorCode.INVALID_VALUE, value, name)
            else:
                grammar[name] = parsed

    found: list[tuple[str, dict[str, str | None]]] = []
    if term := cells.get("term"):
        usage = grammar.pop("usage_status", UsageStatus.PREFERRED)
        details = {
            "usage_note": cells.get("usage_note") or None,
            "source": cells.get("designation_source") or None,
        }
        found.append((term, {"usage_status": usage, **grammar, **details}))
    for usage in LIST_FIELDS:
        found += [
            (text, {"usage_status": usage}) for text in split_list(cells.get(usage) or "")
        ]

    known = {item.text.casefold() for item in entry.designations}
    for text, details in found:
        if len(text) > MAX_TERM_LENGTH:
            fail(ErrorCode.TOO_LONG, text)
        elif text.casefold() in known:
            fail(ErrorCode.DUPLICATE_DESIGNATION, text)
        else:
            known.add(text.casefold())
            entry.designations.append(DesignationIn(text=text, **details))


def _read_row(
    concept: _ConceptDraft,
    row: int,
    cells: dict[Target, str],
    languages: dict[str, str],
    default_language: str | None,
) -> None:
    for name in split_list(cells.get(Target("domains"), "")):
        if len(name) > MAX_DOMAIN_LENGTH:
            concept.errors.append(RowError(row, ErrorCode.TOO_LONG, name[:80], "domains"))
        elif name.casefold() not in {known.casefold() for known in concept.domains}:
            concept.domains.append(name)

    by_language: dict[str | None, dict[str, str]] = {}
    for target, value in cells.items():
        if value and target.field not in ("concept", "domains", "language"):
            by_language.setdefault(target.language, {})[target.field] = value

    if None in by_language:
        named = cells.get(Target("language"), "")
        language = named.lower() or default_language
        content = by_language.pop(None)
        if language is None:
            code, value = ErrorCode.MISSING_LANGUAGE, ""
            concept.errors.append(RowError(row, code, value, "language"))
        elif language not in languages:
            concept.errors.append(RowError(row, ErrorCode.UNKNOWN_LANGUAGE, named, "language"))
        else:
            # A column of its own for this language takes precedence.
            by_language[language] = {**content, **by_language.get(language, {})}

    for language, content in by_language.items():
        _read_language_cells(concept, row, language, content)


def _check_entries(concept: _ConceptDraft) -> None:
    """What can only be said once all rows of the concept are read."""
    for entry in concept.entries.values():
        preferred = [
            item for item in entry.designations if item.usage_status is UsageStatus.PREFERRED
        ]
        if len(preferred) == 1:
            continue
        if len(preferred) > 1:
            code, value = ErrorCode.SEVERAL_PREFERRED, preferred[1].text
        elif entry.designations:
            code, value = ErrorCode.MISSING_PREFERRED, entry.designations[0].text
        else:
            code, value = ErrorCode.MISSING_TERM, next(iter(entry.values.values()), "")
        # A more specific error about the same row says enough.
        if not concept.errors:
            concept.errors.append(RowError(entry.row, code, value[:80]))


def _preferred(entry: _EntryDraft) -> str:
    return next(
        item.text for item in entry.designations if item.usage_status is UsageStatus.PREFERRED
    )


def _drop_duplicates(db: Session, plan: Plan) -> None:
    """Leave out concepts whose preferred term already exists in one of its
    languages, in the termbase or earlier in the file."""
    known: dict[tuple[str, str], uuid.UUID | None] = {
        (language, term.lower()): concept_id
        for language, term, concept_id in db.execute(
            select(TermEntry.language_code, TermEntry.term, TermEntry.concept_id)
        )
    }
    kept = []
    for concept in plan.concepts:
        terms = {language: _preferred(entry) for language, entry in concept.entries.items()}
        keys = {(language, term.lower()): term for language, term in terms.items()}
        clash = next((key for key in keys if key in known), None)
        if clash is not None:
            plan.duplicates.append(Duplicate(concept.row, clash[0], keys[clash], known[clash]))
            continue
        kept.append(concept)
        known.update(dict.fromkeys(keys))
    plan.concepts = kept


def plan_import(
    db: Session,
    content: str,
    *,
    mapping: list[str | None] | None,
    default_language: str | None,
    target_status: TargetStatus,
    skip_duplicates: bool,
) -> Plan:
    """Work out what the file would add, without adding it.

    Raises InvalidMapping for a mapping that cannot belong to this file.
    """
    languages = {
        code: name
        for code, name in db.execute(
            select(Language.code, Language.name).order_by(Language.position)
        )
    }
    if default_language is not None and default_language not in languages:
        raise InvalidMapping(f"{default_language} is not a configured content language")

    plan = Plan()
    try:
        rows = _read(content)
    except csv.Error:
        plan.problem = Problem.UNREADABLE
        return plan
    # Numbered before blank rows are dropped, so the numbers match the file.
    numbered = [(number, row) for number, row in enumerate(rows, start=1) if any(row)]
    if len(numbered) < 2:
        plan.problem = Problem.EMPTY
        return plan

    headers, data = numbered[0][1], numbered[1:]
    targets = _map_columns(headers, mapping, languages)
    plan.columns = [
        Column(
            header,
            target,
            [row[index][:80] for _, row in data if index < len(row) and row[index]][:3],
        )
        for index, (header, target) in enumerate(zip(headers, targets, strict=True))
    ]
    plan.problem = _find_problem(targets, default_language)
    if plan.problem:
        return plan

    drafts: dict[object, _ConceptDraft] = {}
    for number, row in data:
        # Rows may be shorter than the header; cells beyond it have no field.
        cells = {target: cell for target, cell in zip(targets, row, strict=False) if target}
        if not any(cells.values()):
            continue
        key = cells.get(Target("concept")) or number
        concept = drafts.setdefault(key, _ConceptDraft(number))
        _read_row(concept, number, cells, languages, default_language)

    for concept in drafts.values():
        _check_entries(concept)
        plan.errors += concept.errors
        if not concept.errors and concept.entries:
            plan.concepts.append(concept)
    plan.errors.sort(key=lambda error: error.row)

    if skip_duplicates:
        _drop_duplicates(db, plan)

    existing = {name.casefold() for name in db.scalars(select(Domain.name))}
    for concept in plan.concepts:
        for name in concept.domains:
            if name.casefold() not in existing:
                existing.add(name.casefold())
                plan.new_domains.append(name)

    if target_status is TargetStatus.APPROVED:
        plan.held_back = sum(
            not entry.values.get("definition")
            for concept in plan.concepts
            for entry in concept.entries.values()
        )
    return plan


def _status_for(entry: _EntryDraft, target: TargetStatus) -> TermStatus:
    """The chosen status — except that approval still takes a definition, so
    an entry without one is queued for review instead. → D5"""
    if target is TargetStatus.APPROVED and not entry.values.get("definition"):
        return TermStatus.PROPOSED
    return TermStatus(target)


def run_import(db: Session, plan: Plan, target_status: TargetStatus, user: User) -> None:
    """Write what was planned, all of it or nothing."""
    try:
        for name in plan.new_domains:
            db.add(Domain(name=name))
        db.flush()
        domains = {domain.name.casefold(): domain for domain in db.scalars(select(Domain))}

        for draft in plan.concepts:
            entries = [
                (
                    TermEntryCreate(
                        language_code=language,
                        designations=entry.designations,
                        origin=EntryOrigin.IMPORT,
                        **entry.values,
                    ),
                    _status_for(entry, target_status),
                )
                for language, entry in draft.entries.items()
            ]
            concepts.add_concept(
                db, [domains[name.casefold()] for name in draft.domains], entries, user
            )
        db.commit()
    except Exception:
        db.rollback()
        raise
