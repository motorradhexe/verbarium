"""What a CSV column can hold, shared by import and export. → D11

Two layouts, one vocabulary. A column is named after a field — `term`,
`definition` — and optionally a language, `term.de`. With a language in the
name, one row holds a whole concept; without, a `language` column says what
the row is about and several rows form a concept through a common `concept`.
What the export writes, the import reads back without any mapping.
"""

import re
from dataclasses import dataclass

from app.core.text import normalise
from app.models.enums import (
    GrammaticalGender,
    GrammaticalNumber,
    PartOfSpeech,
    TermType,
    UsageStatus,
)

#: About the concept or the row, never with a language.
ROW_FIELDS = ("concept", "domains", "language")
#: About one designation.
DESIGNATION_FIELDS = (
    "term",
    "usage_status",
    "usage_note",
    "term_type",
    "part_of_speech",
    "gender",
    "number",
    "designation_source",
)
#: Several further designations in one cell.
LIST_FIELDS = ("admitted", "deprecated", "forbidden")
#: About the entry.
ENTRY_FIELDS = ("definition", "context_example", "source", "notes")
LANGUAGE_FIELDS = (*DESIGNATION_FIELDS, *LIST_FIELDS, *ENTRY_FIELDS)

#: Between several values in one cell. Not a comma: `Kaffeemühle, elektrisch`
#: is one designation.
LIST_SEPARATOR = " | "
_SPLIT_LIST = re.compile(r"[|;\n]")

#: A spreadsheet runs a cell starting with one of these as a formula, so text
#: a colleague entered could execute on the machine of whoever opens the file.
_FORMULA_STARTS = ("=", "+", "-", "@", "\t", "\r")

ENUM_FIELDS = {
    "usage_status": UsageStatus,
    "term_type": TermType,
    "part_of_speech": PartOfSpeech,
    "gender": GrammaticalGender,
    "number": GrammaticalNumber,
}

#: Other names for the same value, normalised: the labels of the German
#: interface and common abbreviations.
_VALUE_ALIASES = {
    "usage_status": {
        "bevorzugt": "preferred", "vorzugsbenennung": "preferred",
        "zulassig": "admitted", "erlaubt": "admitted", "synonym": "admitted",
        "veraltet": "deprecated",
        "verboten": "forbidden", "nogo": "forbidden", "no-go": "forbidden",
    },
    "term_type": {
        "vollform": "full_form", "full form": "full_form",
        "abkurzung": "abbreviation", "akronym": "acronym",
        "kurzform": "short_form", "short form": "short_form",
    },
    "part_of_speech": {
        "substantiv": "noun", "nomen": "noun", "adjektiv": "adjective", "sonstige": "other",
    },
    "gender": {
        "m": "masculine", "maskulin": "masculine", "maskulinum": "masculine",
        "f": "feminine", "feminin": "feminine", "femininum": "feminine",
        "n": "neuter", "neutrum": "neuter", "utrum": "common",
    },
    "number": {"sg": "singular", "pl": "plural"},
}  # fmt: skip

#: Header names recognised without being told, normalised.
_HEADER_ALIASES = {
    "concept": ("concept id", "concept_id", "id", "konzept", "begriff id", "begriffsnummer"),
    "domains": ("domain", "domane", "domanen", "sachgebiet", "fachgebiet", "subject field"),
    "language": ("sprache", "lang", "language code", "sprachcode"),
    "term": ("benennung", "begriff", "vorzugsbenennung", "preferred term", "preferred", "terminus"),
    "usage_status": ("gebrauch", "gebrauchsstatus", "usage", "usage status"),
    "usage_note": ("gebrauchshinweis", "usage note"),
    "term_type": ("benennungstyp", "term type"),
    "part_of_speech": ("wortart", "part of speech", "pos"),
    "gender": ("genus",),
    "number": ("numerus",),
    "admitted": ("synonym", "synonyme", "synonyms", "zulassig", "zulassige synonyme"),
    "deprecated": ("veraltet", "veraltete benennungen"),
    "forbidden": ("verboten", "verbotene benennungen", "nogo", "no-go", "forbidden terms"),
    "definition": ("beschreibung", "bedeutung", "description"),
    "context_example": ("beispiel", "kontext", "verwendungsbeispiel", "example", "context"),
    "source": ("quelle",),
    "notes": ("anmerkung", "anmerkungen", "interne anmerkungen", "note", "kommentar"),
}

_FIELD_BY_HEADER = {
    alias: field
    for field in (*ROW_FIELDS, *LANGUAGE_FIELDS)
    for alias in (field, *_HEADER_ALIASES.get(field, ()))
}

_LANGUAGE_NAMES = {
    "de": ("deutsch", "german"),
    "en": ("englisch", "english"),
    "fr": ("franzosisch", "french", "francais"),
    "es": ("spanisch", "spanish", "espanol"),
    "it": ("italienisch", "italian", "italiano"),
}


@dataclass(frozen=True)
class Target:
    field: str
    language: str | None = None

    def __str__(self) -> str:
        return f"{self.field}.{self.language}" if self.language else self.field


def parse_target(value: str) -> Target | None:
    """`term.de` or `term`; None if there is no such field."""
    field, _, language = value.partition(".")
    if field in ROW_FIELDS and not language:
        return Target(field)
    if field in LANGUAGE_FIELDS:
        return Target(field, language.lower() or None)
    return None


def guess_target(header: str, languages: dict[str, str]) -> Target | None:
    """What a column most likely holds, going by its header.

    `languages` maps the configured codes to their names. `Definition (EN)`,
    `term.de`, and plain `Deutsch` — a term in that language — all work.
    """
    name = " ".join(normalise(header).split())
    if name in _FIELD_BY_HEADER:
        return Target(_FIELD_BY_HEADER[name])

    for code, configured_name in languages.items():
        for label in (code, normalise(configured_name), *_LANGUAGE_NAMES.get(code, ())):
            if name == label:
                return Target("term", code)
            match = re.fullmatch(rf"(.+?)[\s._\-(\[]+{re.escape(label)}[)\]]?", name)
            field = _FIELD_BY_HEADER.get(match.group(1)) if match else None
            if field in LANGUAGE_FIELDS:
                return Target(field, code)
    return None


def parse_enum(field: str, value: str) -> str | None:
    """The stored value for a cell, or None if it is not one of them."""
    name = " ".join(normalise(value).split())
    name = _VALUE_ALIASES[field].get(name, name)
    return name if name in set(ENUM_FIELDS[field]) else None


def split_list(cell: str) -> list[str]:
    return [item for part in _SPLIT_LIST.split(cell) if (item := part.strip())]


def escape_cell(value: str) -> str:
    return f"'{value}" if value.startswith(_FORMULA_STARTS) else value


def unescape_cell(value: str) -> str:
    """Undo `escape_cell`, so an exported file comes back unchanged."""
    if value.startswith("'") and value[1:].startswith(_FORMULA_STARTS):
        return value[1:]
    return value
