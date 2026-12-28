"""The review queue and the duplicate hint. → D2, D12"""

from fastapi.testclient import TestClient

from app.models.enums import Role
from tests.conftest import entry_json, patch_term
from tests.test_workflow import transition


def create(client: TestClient, term: str, language: str = "de", **fields) -> str:
    response = client.post(
        "/api/concepts", json={"terms": [entry_json(language, term, **fields)]}
    )
    assert response.status_code == 201, response.text
    return response.json()["term_entries"][0]["id"]


def submitted(client: TestClient, as_role, term: str) -> str:
    as_role(Role.EDITOR)
    term_id = create(client, term)
    assert transition(client, term_id, "submit").status_code == 200
    return term_id


def queue(client: TestClient, **params) -> list[str]:
    response = client.get("/api/terms/review-queue", params=params)
    assert response.status_code == 200, response.text
    return [entry["term"] for entry in response.json()["items"]]


class TestReviewQueue:
    def test_it_holds_what_the_role_can_act_on(self, client: TestClient, as_role, languages):
        submitted(client, as_role, "Espresso")
        as_role(Role.EDITOR)
        create(client, "Crema")  # still a draft: the author's, not a reviewer's

        as_role(Role.REVIEWER)

        assert queue(client) == ["Espresso"]

    def test_approved_entries_are_not_in_it(self, client: TestClient, as_role, languages):
        term_id = submitted(client, as_role, "Espresso")
        as_role(Role.REVIEWER)
        transition(client, term_id, "start_review")
        as_role(Role.APPROVER)
        patch_term(client, term_id, definition="Kurz.")
        assert transition(client, term_id, "approve").status_code == 200

        assert queue(client) == []

    def test_below_reviewer_there_is_no_queue(self, client: TestClient, as_role, languages):
        as_role(Role.EDITOR)

        assert client.get("/api/terms/review-queue").status_code == 403

    def test_others_claims_are_hidden_by_default(self, client: TestClient, as_role, languages):
        """Parallel reviewers should not duplicate each other's work. → D2"""
        mine = submitted(client, as_role, "Espresso")
        theirs = submitted(client, as_role, "Crema")
        submitted(client, as_role, "Ristretto")
        approver = as_role(Role.APPROVER)
        client.post(f"/api/terms/{theirs}/assignee", json={"assignee_id": str(approver.id)})

        reviewer = as_role(Role.REVIEWER)
        client.post(f"/api/terms/{mine}/assignee", json={"assignee_id": str(reviewer.id)})

        assert set(queue(client)) == {"Espresso", "Ristretto"}
        assert queue(client, scope="mine") == ["Espresso"]
        assert set(queue(client, scope="all")) == {"Espresso", "Crema", "Ristretto"}


    def test_it_comes_in_pages_with_a_total(self, client: TestClient, as_role, languages):
        """A cut-off queue has to say so, or the rest is never reviewed."""
        for term in ("Espresso", "Crema", "Ristretto"):
            submitted(client, as_role, term)
        as_role(Role.REVIEWER)

        first = client.get("/api/terms/review-queue", params={"limit": 2}).json()

        assert (first["total"], first["limit"], first["offset"]) == (3, 2, 0)
        assert [entry["term"] for entry in first["items"]] == ["Espresso", "Crema"]
        assert queue(client, limit=2, offset=2) == ["Ristretto"]


class TestDuplicateHint:
    def similar(self, client: TestClient, text: str, **params) -> list[str]:
        response = client.get("/api/terms/similar", params={"text": text, **params})
        assert response.status_code == 200, response.text
        return [item["matched"] for item in response.json()]

    def test_it_finds_existing_designations_of_any_status(
        self, client: TestClient, as_role, languages
    ):
        """A duplicate still in review is still a duplicate. → D10"""
        as_role(Role.EDITOR)
        create(client, "Mahlgrad", synonyms=["Mahlfeinheit"], nogo=["Körnung"])

        assert self.similar(client, "mahlfein") == ["Mahlfeinheit"]
        assert self.similar(client, "Kornung") == ["Körnung"]

    def test_it_works_in_both_directions(self, client: TestClient, as_role, languages):
        as_role(Role.EDITOR)
        create(client, "Espresso")

        assert self.similar(client, "Espresso doppio") == ["Espresso"]
        assert self.similar(client, "spress") == ["Espresso"]

    def test_short_input_finds_nothing(self, client: TestClient, as_role, languages):
        as_role(Role.EDITOR)
        create(client, "Espresso")

        assert self.similar(client, "es") == []

    def test_it_can_be_limited_to_a_language(self, client: TestClient, as_role, languages):
        as_role(Role.EDITOR)
        create(client, "Espresso", "de")
        create(client, "Espresso", "en")

        response = client.get("/api/terms/similar", params={"text": "Espresso", "language": "en"})

        assert [item["language_code"] for item in response.json()] == ["en"]

    def test_the_entry_being_edited_does_not_match_itself(
        self, client: TestClient, as_role, languages
    ):
        as_role(Role.EDITOR)
        term_id = create(client, "Espresso")

        assert self.similar(client, "Espresso", exclude_term_id=term_id) == []

    def test_an_underscore_is_not_a_wildcard(self, client: TestClient, as_role, languages):
        as_role(Role.EDITOR)
        create(client, "max_users")
        create(client, "maxXusers")

        assert self.similar(client, "max_users") == ["max_users"]

    def test_a_viewer_may_ask(self, client: TestClient, as_role, languages):
        as_role(Role.EDITOR)
        create(client, "Espresso")
        as_role(Role.VIEWER)

        assert self.similar(client, "Espresso") == ["Espresso"]
