"""Nothing in the termbase is readable without signing in."""

import uuid

from fastapi.testclient import TestClient

from app.main import app

#: What has to answer before anyone can sign in.
PUBLIC = {("get", "/health"), ("get", "/api/setup"), ("post", "/api/setup"),
          ("post", "/api/auth/login"), ("post", "/api/auth/logout")}


def test_every_other_route_asks_for_a_session(client: TestClient) -> None:
    """Walks the API description, so a new route is covered automatically."""
    checked = 0
    for path, operations in app.openapi()["paths"].items():
        for method in operations:
            if (method, path) in PUBLIC:
                continue
            url = path
            while "{" in url:
                start, end = url.index("{"), url.index("}")
                url = f"{url[:start]}{uuid.uuid4()}{url[end + 1:]}"

            response = client.request(method, url)

            assert response.status_code == 401, f"{method.upper()} {path}: {response.status_code}"
            checked += 1

    assert checked > 20
