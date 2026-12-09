"""SQL injection on VAmPI (OWASP API8:2023, finding F-04).

Expected:  looking up a real username returns that user only; unknown names
           (including injection payloads) return 404.
"""

import pytest
from identities import NAME1, NAME2

pytestmark = pytest.mark.api8_injection


def test_lookup_of_existing_user_returns_that_user(api, login):
    """Legitimate access: a normal lookup returns exactly the requested user."""
    response = api.get(f"/users/v1/{NAME2.username}", headers=login(NAME1))

    assert response.status_code == 200
    assert response.json() == {"username": NAME2.username, "email": NAME2.email}


def test_lookup_of_unknown_user_returns_404(api, login):
    """Baseline: an unknown username returns 404."""
    response = api.get("/users/v1/doesnotexist123", headers=login(NAME1))
    assert response.status_code == 404


@pytest.mark.xfail(
    raises=AssertionError,
    strict=True,
    reason="F-04: SQL injection on GET /users/v1/{username}",
)
def test_username_lookup_is_not_vulnerable_to_sql_injection(api, login):
    """A classic ' OR '1'='1 payload must not return another user's data."""
    payload = "doesnotexist123' OR '1'='1"
    response = api.get(f"/users/v1/{payload}", headers=login(NAME1))

    assert response.status_code == 404, (
        f"SQL injection: payload returned status {response.status_code} "
        f"instead of 404 (body: {response.text})"
    )
