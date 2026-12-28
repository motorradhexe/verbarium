"""Order of the term list. → D12, D13"""

import pytest
from fastapi.testclient import TestClient

from app.models.enums import Role
from tests.conftest import entry_json, patch_term


def create(client: TestClient, **terms: str) -> dict:
    """One concept with a term per language: `create(client, de="Welle")`."""
    response = client.post(
        "/api/concepts",
        json={"terms": [entry_json(language, term) for language, term in terms.items()]},
    )
    assert response.status_code == 201, response.text
    return response.json()


def listed(client: TestClient, language: str = "de", **params) -> list[str | None]:
    response = client.get("/api/concepts", params=params)
    assert response.status_code == 200, response.text
    return [
        item["languages"].get(language, {}).get("term") for item in response.json()["items"]
    ]


class TestAlphabetical:
    @pytest.fixture(autouse=True)
    def _termbase(self, client: TestClient, as_role, languages) -> None:
        as_role(Role.EDITOR)
        create(client, de="Zapfen", en="cone")
        create(client, de="äußern")
        create(client, de="Apfel", en="Apple")
        create(client, de="Mahlgut")
        create(client, de="Mahl grad", en="grind size")
        create(client, en="Beaker")

    def test_case_and_diacritics_do_not_matter(self, client: TestClient):
        assert listed(client, sort="term", sort_language="de") == [
            "Apfel", "äußern", "Mahl grad", "Mahlgut", "Zapfen", None,
        ]

    def test_gaps_stay_last_in_reverse(self, client: TestClient):
        assert listed(client, sort="term", sort_language="de", order="desc") == [
            "Zapfen", "Mahlgut", "Mahl grad", "äußern", "Apfel", None,
        ]

    def test_any_language_can_lead(self, client: TestClient):
        order = listed(client, "en", sort="term", sort_language="EN")

        assert order == ["Apple", "Beaker", "cone", "grind size", None, None]

    def test_the_first_configured_language_is_the_default(self, client: TestClient):
        assert listed(client, sort="term")[0] == "Apfel"

    def test_pages_neither_repeat_nor_skip(self, client: TestClient):
        """Two gaps in English tie; the order between them must hold."""
        ids = []
        for offset in range(6):
            page = client.get(
                "/api/concepts",
                params={"sort": "term", "sort_language": "en", "limit": 1, "offset": offset},
            ).json()
            ids += [item["id"] for item in page["items"]]

        assert len(set(ids)) == 6

    def test_it_combines_with_filters(self, client: TestClient):
        assert listed(client, sort="term", query="mahl") == ["Mahl grad", "Mahlgut"]

    def test_a_renamed_term_moves(self, client: TestClient):
        page = client.get("/api/concepts", params={"query": "Zapfen"}).json()
        concept = client.get(f"/api/concepts/{page['items'][0]['id']}").json()
        german = next(e for e in concept["term_entries"] if e["language_code"] == "de")

        assert patch_term(client, german["id"], term="Aal").status_code == 200

        assert listed(client, sort="term")[0] == "Aal"

    def test_an_unknown_order_is_refused(self, client: TestClient):
        assert client.get("/api/concepts", params={"sort": "colour"}).status_code == 422


class TestByChange:
    def test_editing_an_entry_brings_its_concept_to_the_top(
        self, client: TestClient, as_role, languages
    ):
        as_role(Role.EDITOR)
        first = create(client, de="Espresso")
        create(client, de="Crema")
        assert listed(client) == ["Crema", "Espresso"]

        patch_term(client, first["term_entries"][0]["id"], definition="Kurz.")

        assert listed(client) == ["Espresso", "Crema"]
        assert listed(client, order="asc") == ["Crema", "Espresso"]
