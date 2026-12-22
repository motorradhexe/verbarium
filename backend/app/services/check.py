"""The terminology check: what in a text should be worded differently. → D21

Deterministic and without AI. Only approved entries count (D10): a proposal
nobody has agreed to is no reason to correct anyone.

Stricter than search on purpose. Search should find `Mühle` for `Muehle`; a
check has to tell the two apart, because the difference may be exactly what
the forbidden designation is about.
"""

import re
import unicodedata
import uuid
from collections import defaultdict
from dataclasses import dataclass
from enum import StrEnum

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.models.concept import Concept
from app.models.enums import ConceptLifecycle, TermStatus, UsageStatus
from app.models.term import Designation, TermEntry


class Reason(StrEnum):
    """Why a passage is reported."""

    FORBIDDEN = "forbidden"
    DEPRECATED = "deprecated"
    #: The designation is fine, but its concept is out of use. → D7
    RETIRED = "retired"


@dataclass(frozen=True)
class Finding:
    #: Position in the text, counted in Unicode characters.
    start: int
    end: int
    text: str
    reason: Reason
    #: The designation as the termbase has it.
    designation: str
    usage_note: str | None
    #: What to write instead. None for a retired concept without a successor.
    replacement: str | None
    concept_id: uuid.UUID
    #: The same wording is correct in another concept, so a person has to
    #: decide which one is meant.
    allowed_elsewhere: bool


#: Words, runs of white space, and single other characters. The combining
#: marks belong to the word: "ü" may arrive as "u" plus dots.
_TOKEN = re.compile(r"[\w\u0300-\u036f]+|\s+|[^\w\s]")
_DASHES = dict.fromkeys(map(ord, "\u2010\u2011\u2013"), "-")

#: Endings a word in running text may carry beyond the stored form.
_ENDINGS = ("", "e", "en", "n", "s", "es", "er", "ern", "em")
#: After a final e — `elektrische` — also these.
_ENDINGS_AFTER_E = ("r", "m")
#: Shorter words are matched as they stand: with an ending, too many of them
#: are different words.
_MINIMUM_TO_INFLECT = 4


@dataclass(frozen=True)
class _Token:
    start: int
    end: int
    #: As written, in composed form.
    exact: str
    lower: str


@dataclass(frozen=True)
class _Candidate:
    tokens: tuple[_Token, ...]
    designation: Designation
    entry: TermEntry


def _tokenise(text: str) -> list[_Token]:
    tokens = []
    for match in _TOKEN.finditer(text):
        exact = unicodedata.normalize("NFC", match.group())
        exact = " " if exact.isspace() else exact.translate(_DASHES)
        tokens.append(_Token(match.start(), match.end(), exact, exact.lower()))
    return tokens


def _is_abbreviation(word: str) -> bool:
    return len(word) > 1 and word.isupper()


def _closeness(found: _Token, stored: _Token) -> int | None:
    """2 for the same spelling, 1 for other capitals, 0 for an inflected
    form, None for a different word."""
    if found.exact == stored.exact:
        return 2
    if _is_abbreviation(stored.exact):
        # `IT` is not "it"; the only form it takes is a plural s.
        return 0 if found.exact == stored.exact + "s" else None
    if found.lower == stored.lower:
        return 1
    if len(stored.lower) < _MINIMUM_TO_INFLECT or not found.lower.startswith(stored.lower):
        return None
    ending = found.lower[len(stored.lower) :]
    if ending in _ENDINGS or (stored.lower.endswith("e") and ending in _ENDINGS_AFTER_E):
        return 0
    return None


def _match(tokens: list[_Token], at: int, candidate: _Candidate) -> int | None:
    """How closely the text at this position matches; the worst word counts."""
    if at + len(candidate.tokens) > len(tokens):
        return None
    worst = 2
    for offset, stored in enumerate(candidate.tokens):
        closeness = _closeness(tokens[at + offset], stored)
        if closeness is None:
            return None
        worst = min(worst, closeness)
    return worst


def _first_words(word: str) -> set[str]:
    """Every stored form this word could be an inflection of."""
    forms = {word}
    for ending in (*_ENDINGS, *_ENDINGS_AFTER_E):
        if ending and word.endswith(ending):
            forms.add(word[: -len(ending)])
    return forms


def _approved_entries(db: Session, language: str) -> list[TermEntry]:
    return list(
        db.scalars(
            select(TermEntry).where(
                TermEntry.language_code == language, TermEntry.status == TermStatus.APPROVED
            )
        )
    )


def _current_concept(
    concept_id: uuid.UUID, retired: dict[uuid.UUID, uuid.UUID | None]
) -> uuid.UUID | None:
    """Follow successors to a concept still in use. None if the trail ends —
    or runs in a circle, which nothing prevents. → D7"""
    seen = set()
    current: uuid.UUID | None = concept_id
    while current in retired and current not in seen:
        seen.add(current)
        current = retired[current]
    return None if current in retired else current


def check_text(db: Session, text: str, language: str) -> list[Finding]:
    """Forbidden, deprecated, and retired designations, in order of
    appearance.

    The longest designation at a position wins, so a forbidden word inside
    an approved phrase is left alone. Of equally long ones the closest
    spelling wins: with `E-Mail` preferred and `e-mail` forbidden, only the
    latter is reported.
    """
    entries = _approved_entries(db, language.lower())
    preferred = {entry.concept_id: entry.term for entry in entries}
    retired = {
        concept_id: successor
        for concept_id, successor in db.execute(
            select(Concept.id, Concept.superseded_by_id).where(
                Concept.lifecycle == ConceptLifecycle.DEPRECATED
            )
        )
    }

    by_first_word: dict[str, list[_Candidate]] = defaultdict(list)
    for entry in entries:
        for item in entry.designations:
            stored = tuple(_tokenise(item.text))
            by_first_word[stored[0].lower].append(_Candidate(stored, item, entry))

    def reason_for(candidate: _Candidate) -> Reason | None:
        usage = candidate.designation.usage_status
        if usage is UsageStatus.FORBIDDEN:
            return Reason.FORBIDDEN
        if candidate.entry.concept_id in retired:
            return Reason.RETIRED
        return Reason.DEPRECATED if usage is UsageStatus.DEPRECATED else None

    tokens = _tokenise(text)
    findings: list[Finding] = []
    at = 0
    while at < len(tokens):
        matches = [
            (len(candidate.tokens), closeness, candidate)
            for form in _first_words(tokens[at].lower)
            for candidate in by_first_word.get(form, ())
            if (closeness := _match(tokens, at, candidate)) is not None
        ]
        if not matches:
            at += 1
            continue

        longest = max((length, closeness) for length, closeness, _ in matches)
        best = [match[2] for match in matches if match[:2] == longest]
        reported = [(reason, item) for item in best if (reason := reason_for(item))]
        if reported:
            # Forbidden outranks the others if several apply.
            reason, candidate = min(reported, key=lambda pair: list(Reason).index(pair[0]))
            start, end = tokens[at].start, tokens[at + longest[0] - 1].end
            current = _current_concept(candidate.entry.concept_id, retired)
            findings.append(
                Finding(
                    start=start,
                    end=end,
                    text=text[start:end],
                    reason=reason,
                    designation=candidate.designation.text,
                    usage_note=candidate.designation.usage_note,
                    replacement=preferred.get(current) if current else None,
                    concept_id=candidate.entry.concept_id,
                    allowed_elsewhere=len(reported) < len(best),
                )
            )
        at += longest[0]

    return findings
