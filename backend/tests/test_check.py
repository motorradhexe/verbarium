"""The terminology check. → D21

What must *not* be reported matters as much as what must: a check that
cries wolf is switched off.
"""

import pytest
from sqlalchemy.orm import Session

from app.models import Concept, TermEntry, User
from app.models.enums import ConceptLifecycle, Role, TermStatus, UsageStatus
from app.models.term import Designation
from app.services.check import check_text


@pytest.fixture
def add(db: Session, languages):
    user = User(
        email="author@example.org",
        display_name="Author",
        password_hash="not-a-real-hash",
        role=Role.EDITOR,
    )
    db.add(user)
    db.commit()

    def add_concept(
        preferred: str,
        *,
        status: TermStatus = TermStatus.APPROVED,
        language: str = "de",
        retired: bool = False,
        successor: Concept | None = None,
        **others: list[str],
    ) -> Concept:
        concept = Concept(
            created_by_id=user.id,
            lifecycle=ConceptLifecycle.DEPRECATED if retired else ConceptLifecycle.ACTIVE,
            superseded_by_id=successor.id if successor else None,
        )
        items = [(preferred, UsageStatus.PREFERRED)] + [
            (text, UsageStatus(usage)) for usage, texts in others.items() for text in texts
        ]
        concept.term_entries = [
            TermEntry(
                language_code=language,
                term=preferred,
                definition="…",
                status=status,
                created_by_id=user.id,
                designations=[
                    Designation(position=i, text=text, usage_status=usage)
                    for i, (text, usage) in enumerate(items)
                ],
            )
        ]
        db.add(concept)
        db.commit()
        return concept

    return add_concept


def report(db: Session, text: str, language: str = "de") -> list[tuple]:
    return [(f.text, str(f.reason), f.replacement) for f in check_text(db, text, language)]


def test_it_reports_what_to_replace_and_with_what(db, add) -> None:
    add("Mahlgrad", forbidden=["Malgrad"], deprecated=["Körnung"], admitted=["Mahlfeinheit"])

    text = "Der Malgrad (früher: Körnung) heißt Mahlgrad oder Mahlfeinheit."

    assert report(db, text) == [
        ("Malgrad", "forbidden", "Mahlgrad"),
        ("Körnung", "deprecated", "Mahlgrad"),
    ]
    first = check_text(db, text, "de")[0]
    assert text[first.start : first.end] == "Malgrad"


@pytest.mark.parametrize("form", ["Malgrade", "Malgrads", "malgrad", "MALGRAD", "Malgraden"])
def test_inflected_and_recapitalised_forms_count(db, add, form: str) -> None:
    add("Mahlgrad", forbidden=["Malgrad"])
    assert report(db, f"mit {form}.") == [(form, "forbidden", "Mahlgrad")]


@pytest.mark.parametrize("text", ["Malgradeinstellung", "Animalgrad", "Mal grad"])
def test_other_words_do_not(db, add, text: str) -> None:
    add("Mahlgrad", forbidden=["Malgrad"])
    assert report(db, text) == []


def test_phrases_match_word_by_word(db, add) -> None:
    add("Kaffeemühle", forbidden=["elektrische Mühle"])
    assert report(db, "Bei elektrischen\nMühlen gilt") == [
        ("elektrischen\nMühlen", "forbidden", "Kaffeemühle")
    ]


def test_an_approved_phrase_protects_the_word_inside(db, add) -> None:
    add("Kaffeemühle", forbidden=["Mühle"])
    add("Mühle nach Maß")
    assert report(db, "Eine Mühle nach Maß") == []


@pytest.mark.parametrize(
    ("preferred", "forbidden"),
    [("E-Mail", "e-mail"), ("Kaffeemühle", "Kaffeemuehle"), ("Straße", "Strasse"),
     ("drücken", "drucken"), ("Mahlgrad", "Mahl-Grad")],
)
def test_spelling_is_told_apart(db, add, preferred: str, forbidden: str) -> None:
    """The difference may be the very point of the entry."""
    add(preferred, forbidden=[forbidden])
    assert report(db, f"x {preferred} x") == []
    assert report(db, f"x {forbidden} x") == [(forbidden, "forbidden", preferred)]


def test_an_abbreviation_is_not_the_lowercase_word(db, add) -> None:
    add("information technology", language="en", forbidden=["IT"])
    assert report(db, "Does it work?", "en") == []
    assert report(db, "Ask IT.", "en") == [("IT", "forbidden", "information technology")]


def test_decomposed_umlauts_are_recognised(db, add) -> None:
    add("Kaffeemühle", forbidden=["Mühle"])
    assert len(report(db, "Die Mu\u0308hle")) == 1


def test_a_retired_concept_points_to_its_successor(db, add) -> None:
    current = add("Vollautomat")
    middle = add("Kaffeevollautomat", retired=True, successor=current)
    add("Automat", retired=True, successor=middle)
    add("Perkolator", retired=True)

    assert report(db, "Automat, Perkolator, Vollautomat") == [
        ("Automat", "retired", "Vollautomat"),
        ("Perkolator", "retired", None),
    ]


def test_successors_in_a_circle_do_not_hang(db, add) -> None:
    one = add("Eins", retired=True)
    two = add("Zwei", retired=True, successor=one)
    one.superseded_by_id = two.id
    db.commit()
    assert report(db, "Eins") == [("Eins", "retired", None)]


def test_a_word_correct_elsewhere_is_marked(db, add) -> None:
    add("Kaffeemühle", forbidden=["Mühle"])
    add("Mühle")
    assert [f.allowed_elsewhere for f in check_text(db, "Die Mühle", "de")] == [True]


def test_only_approved_entries_of_the_language_count(db, add) -> None:
    add("Mahlgrad", forbidden=["Malgrad"], status=TermStatus.IN_REVIEW)
    add("grind size", language="en", forbidden=["Malgrad"])
    assert report(db, "Malgrad") == []


def test_the_endpoint(client, as_role, add) -> None:
    concept = add("Mahlgrad", forbidden=["Malgrad"])
    as_role(Role.VIEWER)

    response = client.post("/api/check", json={"text": "Malgrad", "language": "DE"})

    assert response.status_code == 200, response.text
    assert response.json()["findings"][0]["concept_id"] == str(concept.id)
    unknown = client.post("/api/check", json={"text": "x", "language": "fr"})
    assert unknown.status_code == 422
