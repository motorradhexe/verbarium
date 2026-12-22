"""Exporting approved terminology as CSV. → D10, D11"""

import csv
import io
from enum import StrEnum

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.models.concept import Concept
from app.models.enums import TermStatus, UsageStatus
from app.models.term import TermEntry
from app.models.workspace import Language
from app.services import concepts
from app.services.csv_format import ENTRY_FIELDS, LIST_FIELDS, LIST_SEPARATOR, escape_cell


class Layout(StrEnum):
    #: One row per concept, columns per language: for reading and editing in
    #: a spreadsheet. Leaves out grammar and usage notes.
    CONCEPTS = "concepts"
    #: One row per designation, with every field.
    DESIGNATIONS = "designations"


class Delimiter(StrEnum):
    COMMA = "comma"
    #: What Excel expects where the comma is the decimal separator.
    SEMICOLON = "semicolon"


_DELIMITERS = {Delimiter.COMMA: ",", Delimiter.SEMICOLON: ";"}


def _approved(concept: Concept) -> list[TermEntry]:
    return [entry for entry in concept.term_entries if entry.status is TermStatus.APPROVED]


def _domains(concept: Concept) -> str:
    return LIST_SEPARATOR.join(sorted(domain.name for domain in concept.domains))


def _concept_rows(found: list[Concept], languages: list[str], entry_fields: list[str]):
    yield [
        "concept",
        "domains",
        *(
            f"{field}.{code}"
            for code in languages
            for field in ("term", *LIST_FIELDS, *entry_fields)
        ),
    ]
    for concept in found:
        entries = {entry.language_code: entry for entry in _approved(concept)}
        row = [str(concept.id), _domains(concept)]
        for code in languages:
            entry = entries.get(code)
            if entry is None:
                row += [""] * (1 + len(LIST_FIELDS) + len(entry_fields))
                continue
            row.append(entry.term)
            for usage in LIST_FIELDS:
                row.append(
                    LIST_SEPARATOR.join(
                        item.text
                        for item in entry.designations
                        if item.usage_status is UsageStatus(usage)
                    )
                )
            row += [getattr(entry, field) or "" for field in entry_fields]
        yield row


def _designation_rows(found: list[Concept], languages: list[str], entry_fields: list[str]):
    yield [
        "concept", "domains", "language", "term", "usage_status", "usage_note", "term_type",
        "part_of_speech", "gender", "number", "designation_source", *entry_fields,
        "lifecycle", "origin", "updated_at",
    ]  # fmt: skip
    for concept in found:
        for entry in sorted(_approved(concept), key=lambda e: languages.index(e.language_code)):
            for item in entry.designations:
                yield [
                    str(concept.id),
                    _domains(concept),
                    entry.language_code,
                    item.text,
                    item.usage_status,
                    item.usage_note or "",
                    item.term_type or "",
                    item.part_of_speech or "",
                    item.gender or "",
                    item.number or "",
                    item.source or "",
                    *(getattr(entry, field) or "" for field in entry_fields),
                    concept.lifecycle,
                    entry.origin,
                    entry.updated_at.isoformat(timespec="seconds"),
                ]


def export_csv(
    db: Session,
    filters: concepts.ConceptFilters,
    layout: Layout,
    delimiter: Delimiter,
    *,
    with_notes: bool,
) -> str:
    """The approved entries of the matching concepts.

    `with_notes` is left to the caller, who knows the role. → D18
    """
    languages = list(db.scalars(select(Language.code).order_by(Language.position)))
    entry_fields = [field for field in ENTRY_FIELDS if field != "notes" or with_notes]
    rows = _concept_rows if layout is Layout.CONCEPTS else _designation_rows

    output = io.StringIO()
    writer = csv.writer(output, delimiter=_DELIMITERS[delimiter])
    for row in rows(concepts.export_concepts(db, filters), languages, entry_fields):
        writer.writerow([escape_cell(str(cell)) for cell in row])
    return output.getvalue()
