"""An Admin sets a new password for someone else."""

from fastapi.testclient import TestClient

from app.models.enums import Role
from tests.conftest import USER_PASSWORD, sign_in

NEW_PASSWORD = "a brand new passphrase"


def test_an_admin_sets_a_new_password(client: TestClient, accounts, as_role) -> None:
    reviewer = accounts[Role.REVIEWER]
    as_role(Role.ADMIN)
    response = client.post(
        f"/api/users/{reviewer.id}/password", json={"new_password": NEW_PASSWORD}
    )
    assert response.status_code == 204

    client.cookies.clear()
    refused = client.post(
        "/api/auth/login", json={"email": reviewer.email, "password": USER_PASSWORD}
    )
    assert refused.status_code == 401
    sign_in(client, reviewer.email, NEW_PASSWORD)


def test_the_accounts_sessions_end(client: TestClient, accounts, as_role) -> None:
    reviewer = accounts[Role.REVIEWER]
    as_role(Role.REVIEWER)
    reviewer_cookies = dict(client.cookies)

    as_role(Role.ADMIN)
    client.post(f"/api/users/{reviewer.id}/password", json={"new_password": NEW_PASSWORD})

    client.cookies.clear()
    client.cookies.update(reviewer_cookies)
    assert client.get("/api/auth/me").status_code == 401


def test_the_password_policy_applies(client: TestClient, accounts, as_role) -> None:
    as_role(Role.ADMIN)
    target = accounts[Role.VIEWER].id
    response = client.post(f"/api/users/{target}/password", json={"new_password": "short"})
    assert response.status_code == 422


def test_only_an_admin_resets_passwords(client: TestClient, accounts, as_role) -> None:
    as_role(Role.APPROVER)
    target = accounts[Role.VIEWER].id
    response = client.post(f"/api/users/{target}/password", json={"new_password": NEW_PASSWORD})
    assert response.status_code == 403


def test_an_unknown_account_is_404(client: TestClient, accounts, as_role) -> None:
    as_role(Role.ADMIN)
    missing = "00000000-0000-0000-0000-000000000000"
    response = client.post(f"/api/users/{missing}/password", json={"new_password": NEW_PASSWORD})
    assert response.status_code == 404
