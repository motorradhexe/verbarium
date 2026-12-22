"""Search tolerates how German is written and inflected. → D16"""

import pytest
from fastapi.testclient import TestClient

from app.core.text import stem
from app.models.enums import Role
from tests.conftest import entry_json


@pytest.fixture
def glossary(client: TestClient, as_role, languages) -> None:
    as_role(Role.EDITOR)
    for term, definition in [
        ("Kaffeemühle, elektrisch", "Mahlt Bohnen."),
        ("Milch-Aufschäumer", "Erzeugt Schaum."),
        ("Muehlrad", "Rad einer Mühle, das sich drehen kann."),
        ("100% Arabica", "Sortenrein."),
        ("Kanne", "Gefäß."),
    ]:
        response = client.post(
            "/api/concepts", json={"terms": [entry_json("de", term, definition=definition)]}
        )
        assert response.status_code == 201


def found(client: TestClient, query: str) -> set[str]:
    page = client.get("/api/concepts", params={"query": query}).json()
    return {item["languages"]["de"]["term"] for item in page["items"]}


@pytest.mark.parametrize(
    "query",
    [
        "Kaffeemühlen",
        "Kaffee-Mühle",
        "Kaffee Mühle",
        "kaffeemuehle",
        "KAFFEEMUEHLEN",
        "elektrische Kaffeemühle",
        "kaffeemühle, elektrisch",
        "kaffeemü",
    ],
)
def test_it_finds_the_entry_however_it_is_typed(client, glossary, query: str) -> None:
    assert found(client, query) == {"Kaffeemühle, elektrisch"}


@pytest.mark.parametrize("query", ["Milchaufschäumer", "Milch-Aufschäumer", "aufschäumern"])
def test_a_hyphen_in_the_entry_does_not_matter(client, glossary, query: str) -> None:
    assert found(client, query) == {"Milch-Aufschäumer"}


def test_an_umlaut_finds_its_transcription(client, glossary) -> None:
    assert found(client, "Mühlrad") == {"Muehlrad"}


def test_every_word_has_to_occur(client, glossary) -> None:
    assert found(client, "Kaffeemühle manuell") == set()


@pytest.mark.parametrize(("query", "expected"), [("%", {"100% Arabica"}), ("_", set())])
def test_wildcards_are_ordinary_characters(client, glossary, query, expected) -> None:
    assert found(client, query) == expected


def test_a_short_word_is_not_cut_to_something_common(client, glossary) -> None:
    """`Kanne` must not find the definition that says "kann"."""
    assert found(client, "Kanne") == {"Kanne"}


@pytest.mark.parametrize(
    "text", ["Kaffeemühlen, elektrisch", "Kaffee-Mühle", "Kaffee Mühle", "Kaffeemühlen"]
)
def test_the_duplicate_hint_is_as_tolerant(client, glossary, text: str) -> None:
    hits = client.get("/api/terms/similar", params={"text": text, "language": "de"}).json()
    assert "Kaffeemühle, elektrisch" in {hit["term"] for hit in hits}


@pytest.mark.parametrize(
    ("word", "expected"),
    [
        ("kaffeemuhlen", "kaffeemuhl"),
        ("bohnen", "bohne"),
        ("kanne", "kanne"),
        ("mahlgrads", "mahlgrad"),
    ],
)
def test_stem(word: str, expected: str) -> None:
    assert stem(word) == expected
