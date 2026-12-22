"""Designations: every way of naming a concept is its own record. → D20"""

from fastapi.testclient import TestClient

from app.models import TermStatus
from app.models.enums import Role
from tests.conftest import designations, entry_json, patch_term
from tests.test_workflow import advance_to_review, first_term, transition

FULL = [
    {
        "text": "Mahlgrad",
        "usage_status": "preferred",
        "part_of_speech": "noun",
        "gender": "masculine",
        "number": "singular",
        "source": "DIN 10766",
    },
    {"text": "Mahlfeinheit", "usage_status": "admitted"},
    {
        "text": "Körnung",
        "usage_status": "forbidden",
        "usage_note": "Bezeichnet beim Röstkaffee etwas anderes.",
    },
]


def create(client: TestClient, items: list[dict], **fields):
    return client.post(
        "/api/concepts",
        json={"terms": [{"language_code": "de", "designations": items, **fields}]},
    )


def approved_entry(client: TestClient, as_role) -> str:
    as_role(Role.EDITOR)
    concept = create(client, FULL, definition="Feinheit des gemahlenen Kaffees.").json()
    term_id = first_term(concept)
    advance_to_review(client, as_role, term_id)
    as_role(Role.APPROVER)
    assert transition(client, term_id, "approve").status_code == 200
    as_role(Role.EDITOR)
    return term_id


class TestStorage:
    def test_every_designation_keeps_its_own_data(self, client: TestClient, as_role, languages):
        as_role(Role.EDITOR)
        entry = create(client, FULL).json()["term_entries"][0]

        assert entry["term"] == "Mahlgrad"
        stored = [
            {key: value for key, value in item.items() if value is not None and key != "id"}
            for item in entry["designations"]
        ]
        assert stored == FULL

    def test_the_preferred_designation_comes_first(self, client: TestClient, as_role, languages):
        as_role(Role.EDITOR)
        reordered = [FULL[2], FULL[0], FULL[1]]

        entry = create(client, reordered).json()["term_entries"][0]

        assert entry["designations"][0]["text"] == "Mahlgrad"

    def test_the_term_list_shows_the_preferred_designation(
        self, client: TestClient, as_role, languages
    ):
        as_role(Role.EDITOR)
        create(client, FULL)

        row = client.get("/api/concepts").json()["items"][0]

        assert row["languages"]["de"]["term"] == "Mahlgrad"


class TestValidation:
    def test_one_preferred_designation_is_required(self, client: TestClient, as_role, languages):
        as_role(Role.EDITOR)

        assert create(client, [{"text": "Mahlgrad", "usage_status": "admitted"}]).status_code == 422

    def test_two_preferred_designations_are_refused(self, client: TestClient, as_role, languages):
        as_role(Role.EDITOR)
        two = [
            {"text": "Mahlgrad", "usage_status": "preferred"},
            {"text": "Mahlfeinheit", "usage_status": "preferred"},
        ]

        assert create(client, two).status_code == 422

    def test_a_designation_may_not_appear_twice(self, client: TestClient, as_role, languages):
        """Not even differing only in case."""
        as_role(Role.EDITOR)
        twice = [
            {"text": "Mahlgrad", "usage_status": "preferred"},
            {"text": "mahlgrad", "usage_status": "forbidden"},
        ]

        assert create(client, twice).status_code == 422

    def test_a_blank_designation_is_refused(self, client: TestClient, as_role, languages):
        as_role(Role.EDITOR)

        assert create(client, [{"text": "  ", "usage_status": "preferred"}]).status_code == 422

    def test_an_update_follows_the_same_rules(self, client: TestClient, as_role, languages):
        as_role(Role.EDITOR)
        term_id = first_term(create(client, FULL).json())

        response = patch_term(
            client, term_id, designations=[{"text": "Mahlgrad", "usage_status": "admitted"}]
        )

        assert response.status_code == 422


class TestUpdate:
    def test_the_list_is_replaced_as_a_whole(self, client: TestClient, as_role, languages):
        as_role(Role.EDITOR)
        term_id = first_term(create(client, FULL).json())

        entry = patch_term(client, term_id, designations=designations("Feinheit")).json()

        assert [item["text"] for item in entry["designations"]] == ["Feinheit"]
        assert entry["term"] == "Feinheit"

    def test_search_follows_the_new_designations(self, client: TestClient, as_role, languages):
        as_role(Role.EDITOR)
        term_id = first_term(create(client, FULL).json())
        assert client.get("/api/concepts", params={"query": "korn"}).json()["total"] == 1

        patch_term(client, term_id, designations=designations("Mahlgrad"))

        assert client.get("/api/concepts", params={"query": "korn"}).json()["total"] == 0

    def test_the_history_shows_each_designation_with_its_data(
        self, client: TestClient, as_role, languages
    ):
        as_role(Role.EDITOR)
        term_id = first_term(
            client.post("/api/concepts", json={"terms": [entry_json("de", "Mahlgrad")]}).json()
        )

        patch_term(client, term_id, designations=FULL[:2])
        change = client.get(f"/api/terms/{term_id}/history").json()[0]

        assert change["field"] == "designations"
        assert change["old_value"] == "Mahlgrad (preferred)"
        assert change["new_value"] == (
            'Mahlgrad (preferred, noun, masculine, singular, source: "DIN 10766"); '
            "Mahlfeinheit (admitted)"
        )


class TestReapproval:
    """Which designation changes undo an approval. → D19, D20"""

    def test_a_new_wording_does(self, client: TestClient, as_role, languages):
        term_id = approved_entry(client, as_role)
        changed = [*FULL[:2], {**FULL[2], "text": "Mahlung"}]

        assert patch_term(client, term_id, designations=changed).json()["status"] == "draft"

    def test_a_changed_usage_status_does(self, client: TestClient, as_role, languages):
        """Turning a forbidden designation into a permitted one changes what
        the approval vouched for."""
        term_id = approved_entry(client, as_role)
        changed = [*FULL[:2], {**FULL[2], "usage_status": "admitted"}]

        assert patch_term(client, term_id, designations=changed).json()["status"] == "draft"

    def test_correcting_a_note_or_the_grammar_does_not(
        self, client: TestClient, as_role, languages
    ):
        term_id = approved_entry(client, as_role)
        changed = [
            {**FULL[0], "gender": "feminine"},
            FULL[1],
            {**FULL[2], "usage_note": "Anderer Hinweis."},
        ]

        response = patch_term(client, term_id, designations=changed)

        assert response.json()["status"] == TermStatus.APPROVED

    def test_reordering_does_not(self, client: TestClient, as_role, languages):
        term_id = approved_entry(client, as_role)

        response = patch_term(client, term_id, designations=[FULL[0], FULL[2], FULL[1]])

        assert response.json()["status"] == TermStatus.APPROVED

    def test_an_unchanged_definition_sent_along_does_not(
        self, client: TestClient, as_role, languages
    ):
        """The editor always sends the definition; only a different one counts."""
        term_id = approved_entry(client, as_role)
        changed = [{**FULL[0], "gender": "feminine"}, *FULL[1:]]

        response = patch_term(
            client, term_id, designations=changed, definition="Feinheit des gemahlenen Kaffees."
        )

        assert response.json()["status"] == TermStatus.APPROVED

    def test_a_different_definition_still_does(self, client: TestClient, as_role, languages):
        term_id = approved_entry(client, as_role)

        response = patch_term(client, term_id, definition="Wie fein der Kaffee gemahlen ist.")

        assert response.json()["status"] == "draft"


#: The same three designations, only the grammar of the first corrected.
GRAMMAR_ONLY = [{**FULL[0], "gender": "feminine"}, *FULL[1:]]


class TestVersioning:
    """A change to the designations alone is still a change to the entry. → D4"""

    def test_a_grammar_correction_raises_the_version(self, client: TestClient, as_role, languages):
        as_role(Role.EDITOR)
        term_id = first_term(create(client, FULL).json())
        before = client.get(f"/api/terms/{term_id}").json()

        response = patch_term(client, term_id, designations=GRAMMAR_ONLY)

        after = response.json()
        assert after["version"] == before["version"] + 1
        assert after["updated_at"] > before["updated_at"]

    def test_a_stale_save_after_a_grammar_correction_is_refused(
        self, client: TestClient, as_role, languages
    ):
        as_role(Role.EDITOR)
        term_id = first_term(create(client, FULL).json())
        stale = client.get(f"/api/terms/{term_id}").json()["version"]
        patch_term(client, term_id, designations=GRAMMAR_ONLY)

        response = client.patch(
            f"/api/terms/{term_id}", json={"version": stale, "definition": "Überschreibt."}
        )

        assert response.status_code == 409

    def test_text_moved_between_note_and_source_is_a_change(
        self, client: TestClient, as_role, languages
    ):
        as_role(Role.EDITOR)
        first = [{**FULL[0], "usage_note": "DIN, source: handbook", "source": None}, *FULL[1:]]
        moved = [{**FULL[0], "usage_note": "DIN", "source": "handbook"}, *FULL[1:]]
        term_id = first_term(create(client, first).json())
        version = client.get(f"/api/terms/{term_id}").json()["version"]

        response = patch_term(client, term_id, designations=moved)

        assert response.json()["version"] == version + 1
        history = client.get(f"/api/terms/{term_id}/history").json()
        assert any(item["field"] == "designations" for item in history)

    def test_an_identical_list_changes_nothing(self, client: TestClient, as_role, languages):
        """Two identical saves must not both replace the rows. → D4"""
        as_role(Role.EDITOR)
        term_id = first_term(create(client, FULL).json())
        before = client.get(f"/api/terms/{term_id}").json()

        response = patch_term(client, term_id, designations=FULL)

        after = response.json()
        assert after["version"] == before["version"]
        assert [d["id"] for d in after["designations"]] == [d["id"] for d in before["designations"]]
