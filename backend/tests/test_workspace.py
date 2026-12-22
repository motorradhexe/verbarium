"""Workspace name and content languages after setup. → D14"""

import pytest
from fastapi.testclient import TestClient

from app.models.enums import Role
from tests.conftest import entry_json


def codes(response) -> list[str]:
    return [language["code"] for language in response.json()["languages"]]


def put(client: TestClient, *choices: str | dict):
    body = [choice if isinstance(choice, dict) else {"code": choice} for choice in choices]
    return client.put("/api/workspace/languages", json={"languages": body})


def test_everyone_signed_in_reads_the_languages_in_order(client, languages, as_role) -> None:
    as_role(Role.VIEWER)
    response = client.get("/api/workspace")
    assert response.status_code == 200
    assert codes(response) == ["de", "en"]
    assert response.json()["languages"][0]["name"] == "German"


def test_reading_requires_signing_in(client, languages) -> None:
    assert client.get("/api/workspace").status_code == 401


@pytest.mark.parametrize("role", [Role.VIEWER, Role.EDITOR, Role.APPROVER])
def test_only_an_admin_changes_the_workspace(client, languages, as_role, role) -> None:
    as_role(role)
    assert put(client, "de", "en", "fr").status_code == 403
    assert client.patch("/api/workspace", json={"name": "Elsewhere"}).status_code == 403


def test_an_admin_renames_the_workspace(client, languages, as_role) -> None:
    as_role(Role.ADMIN)
    response = client.patch("/api/workspace", json={"name": "  Kaffee  "})
    assert response.status_code == 200
    assert response.json()["name"] == "Kaffee"
    assert client.get("/api/workspace").json()["name"] == "Kaffee"


def test_adding_a_language_uses_its_iso_name(client, languages, as_role) -> None:
    as_role(Role.ADMIN)
    response = put(client, "de", "en", "fr")
    assert response.status_code == 200
    assert codes(response) == ["de", "en", "fr"]
    assert response.json()["languages"][2]["name"] == "French"


def test_the_order_given_is_the_column_order(client, languages, as_role) -> None:
    as_role(Role.ADMIN)
    response = put(client, "en", {"code": "de", "name": "Deutsch"})
    assert codes(response) == ["en", "de"]
    assert [item["position"] for item in response.json()["languages"]] == [0, 1]
    assert response.json()["languages"][1]["name"] == "Deutsch"


def test_an_unused_language_can_be_removed(client, languages, as_role) -> None:
    as_role(Role.ADMIN)
    assert codes(put(client, "de")) == ["de"]


def test_a_language_in_use_is_kept_and_named(client, languages, as_role) -> None:
    as_role(Role.ADMIN)
    created = client.post("/api/concepts", json={"terms": [entry_json("en", "grind size")]})
    assert created.status_code == 201

    response = put(client, "de", "fr")
    assert response.status_code == 409
    assert "en" in response.json()["detail"]
    assert "1 entry" in response.json()["detail"]
    # Refused as a whole: fr was not added either.
    assert codes(client.get("/api/workspace")) == ["de", "en"]


def test_at_least_one_language_remains(client, languages, as_role) -> None:
    as_role(Role.ADMIN)
    assert put(client).status_code == 422


@pytest.mark.parametrize("code", ["xx", "de-DE", ""])
def test_only_iso_639_1_codes(client, languages, as_role, code) -> None:
    as_role(Role.ADMIN)
    assert put(client, "de", code).status_code == 422


def test_a_language_appears_once(client, languages, as_role) -> None:
    as_role(Role.ADMIN)
    assert put(client, "de", "DE").status_code == 422


def test_a_new_language_takes_entries(client, languages, as_role) -> None:
    as_role(Role.ADMIN)
    put(client, "de", "en", "fr")
    response = client.post("/api/concepts", json={"terms": [entry_json("fr", "mouture")]})
    assert response.status_code == 201
