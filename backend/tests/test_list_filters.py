"""Term list filters added with D12 and D13: date range and "my proposals"."""

import uuid
from datetime import UTC, datetime
from itertools import combinations

import pytest
from fastapi.testclient import TestClient
from sqlalchemy import update
from sqlalchemy.orm import Session

from app.models import Concept, TermEntry
from app.models.enums import Role
from tests.conftest import entry_json


def create(client: TestClient, term: str) -> dict:
    response = client.post("/api/concepts", json={"terms": [entry_json("de", term)]})
    assert response.status_code == 201, response.text
    return response.json()


def stamp(db: Session, concept: dict, *, created: str, changed: str, entry_changed: str):
    """Set the timestamps directly — through the API they would all be now."""
    concept_id = uuid.UUID(concept["id"])
    db.execute(
        update(Concept)
        .where(Concept.id == concept_id)
        .values(
            created_at=datetime.fromisoformat(created).replace(tzinfo=UTC),
            updated_at=datetime.fromisoformat(changed).replace(tzinfo=UTC),
        )
        .execution_options(synchronize_session=False)
    )
    db.execute(
        update(TermEntry)
        .where(TermEntry.concept_id == concept_id)
        .values(updated_at=datetime.fromisoformat(entry_changed).replace(tzinfo=UTC))
        .execution_options(synchronize_session=False)
    )
    db.commit()
    db.expire_all()


def names(client: TestClient, **params) -> set[str]:
    page = client.get("/api/concepts", params=params).json()
    return {item["languages"]["de"]["term"] for item in page["items"]}


@pytest.fixture
def dated(client: TestClient, db: Session, as_role, languages) -> None:
    """Three concepts whose dates differ in a way each test can tell apart.

    - Espresso: created and changed in March.
    - Crema: created in January, its entry changed in June — the concept row
      itself untouched since January.
    - Ristretto: created and changed in June.
    """
    as_role(Role.EDITOR)
    stamp(db, create(client, "Espresso"), created="2026-03-10 12:00",
          changed="2026-03-10 12:00", entry_changed="2026-03-10 12:00")
    stamp(db, create(client, "Crema"), created="2026-01-05 08:00",
          changed="2026-01-05 08:00", entry_changed="2026-06-20 09:00")
    stamp(db, create(client, "Ristretto"), created="2026-06-01 00:00",
          changed="2026-06-30 23:59", entry_changed="2026-06-30 23:59")


class TestDateRange:
    """→ D13"""

    def test_changed_is_the_default(self, client: TestClient, dated):
        assert names(client, date_from="2026-06-01") == {"Crema", "Ristretto"}

    def test_a_change_to_an_entry_counts_as_a_change_to_the_concept(
        self, client: TestClient, dated
    ):
        """Crema's concept row is from January; its entry changed in June."""
        assert "Crema" in names(client, date_from="2026-06-15", date_to="2026-06-25")

    def test_created_looks_only_at_creation(self, client: TestClient, dated):
        assert names(client, date_field="created", date_from="2026-06-01") == {"Ristretto"}
        assert names(client, date_field="created", date_to="2026-01-31") == {"Crema"}

    def test_the_last_day_counts_in_full(self, client: TestClient, dated):
        """Ristretto changed at 23:59 on the 30th — still inside a range ending on the 30th."""
        assert "Ristretto" in names(client, date_from="2026-06-30", date_to="2026-06-30")

    def test_the_day_after_the_range_does_not(self, client: TestClient, dated):
        assert names(client, date_from="2026-03-11", date_to="2026-05-31") == set()

    def test_an_invalid_date_is_refused(self, client: TestClient, dated):
        assert client.get("/api/concepts", params={"date_from": "June"}).status_code == 422

    def test_the_last_possible_day_means_no_upper_bound(self, client: TestClient, dated):
        """9999-12-31 has no day after it; it must not overflow into a 500."""
        assert "Ristretto" in names(client, date_from="2026-06-30", date_to="9999-12-31")


class TestMyProposals:
    """→ D12"""

    def test_only_entries_the_user_created(
        self, client: TestClient, as_role, languages
    ):
        contributor = as_role(Role.CONTRIBUTOR)
        create(client, "Kafee")
        as_role(Role.EDITOR)
        create(client, "Espresso")

        as_role(Role.CONTRIBUTOR)

        assert names(client, created_by_id=str(contributor.id)) == {"Kafee"}


class TestCombinedFilters:
    """Filters about the entry have to work together, on the same entry. → D12"""

    def test_every_pair_of_entry_filters(self, client: TestClient, as_role, languages):
        editor = as_role(Role.EDITOR)
        create(client, "Espresso")
        filters = {
            "language": "de",
            "status": "draft",
            "query": "espresso",
            "created_by": str(editor.id),
        }

        for first, second in combinations(filters, 2):
            chosen = {first: filters[first], second: filters[second]}
            assert names(client, **chosen) == {"Espresso"}, chosen

    def test_one_entry_has_to_match_all_of_them(self, client: TestClient, as_role, languages):
        as_role(Role.EDITOR)
        terms = [entry_json("de", "Mahlgrad"), entry_json("en", "grind size")]
        client.post("/api/concepts", json={"terms": terms})

        assert names(client, language="de", query="grind") == set()
        assert names(client, language="en", query="grind") == {"Mahlgrad"}
