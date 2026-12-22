"""Maintaining domains: create, rename, delete. → D9"""

import pytest
from fastapi.testclient import TestClient

from app.models.enums import Role
from tests.conftest import entry_json


def create(client: TestClient, name: str) -> dict:
    response = client.post("/api/domains", json={"name": name})
    assert response.status_code == 201, response.text
    return response.json()


def test_an_editor_renames_a_domain(client, as_role) -> None:
    as_role(Role.EDITOR)
    domain = create(client, "Preparaton")
    response = client.patch(f"/api/domains/{domain['id']}", json={"name": "Preparation"})
    assert response.status_code == 200
    assert [item["name"] for item in client.get("/api/domains").json()] == ["Preparation"]


def test_renaming_to_a_taken_name_is_refused(client, as_role) -> None:
    as_role(Role.EDITOR)
    create(client, "Preparation")
    other = create(client, "Beans")
    response = client.patch(f"/api/domains/{other['id']}", json={"name": "Preparation"})
    assert response.status_code == 409


def test_an_unused_domain_can_be_deleted(client, as_role) -> None:
    as_role(Role.EDITOR)
    domain = create(client, "Obsolete")
    assert client.delete(f"/api/domains/{domain['id']}").status_code == 204
    assert client.get("/api/domains").json() == []


def test_a_domain_in_use_is_not_deleted(client, languages, as_role) -> None:
    as_role(Role.EDITOR)
    domain = create(client, "Preparation")
    client.post(
        "/api/concepts",
        json={"domain_ids": [domain["id"]], "terms": [entry_json("de", "Mahlgrad")]},
    )
    response = client.delete(f"/api/domains/{domain['id']}")
    assert response.status_code == 409
    assert "1 concept is" in response.json()["detail"]


@pytest.mark.parametrize("role", [Role.VIEWER, Role.CONTRIBUTOR])
def test_below_editor_domains_are_read_only(client, as_role, role) -> None:
    as_role(Role.EDITOR)
    domain = create(client, "Preparation")
    as_role(role)
    assert client.patch(f"/api/domains/{domain['id']}", json={"name": "X"}).status_code == 403
    assert client.delete(f"/api/domains/{domain['id']}").status_code == 403


def test_an_unknown_domain_is_404(client, as_role) -> None:
    as_role(Role.EDITOR)
    missing = "00000000-0000-0000-0000-000000000000"
    assert client.delete(f"/api/domains/{missing}").status_code == 404


def test_a_concept_filed_after_the_check_still_blocks_the_delete(
    client, languages, as_role, monkeypatch
) -> None:
    """The count can be out of date by the time the delete runs; the foreign
    key must then refuse rather than cascade into concept_domains."""
    from app.services import concepts as concept_service

    as_role(Role.EDITOR)
    domain = create(client, "Preparation")
    concept = client.post(
        "/api/concepts",
        json={"domain_ids": [domain["id"]], "terms": [entry_json("de", "Mahlgrad")]},
    ).json()
    counts = iter([0, 1])  # stale at first, then what the database holds
    monkeypatch.setattr(concept_service, "_concepts_filed_under", lambda db, _id: next(counts))

    response = client.delete(f"/api/domains/{domain['id']}")

    assert response.status_code == 409
    assert [
        item["name"] for item in client.get(f"/api/concepts/{concept['id']}").json()["domains"]
    ] == ["Preparation"]
