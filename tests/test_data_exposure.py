"""Excessive data exposure on VAmPI (OWASP API3:2023, finding F-02).

Expected:  any user can list accounts (username and email only); no endpoint
           exposes passwords, and the debug endpoint is not reachable.
"""

import pytest
from identities import ALL, NAME1

pytestmark = pytest.mark.api3_property_auth


def test_user_list_works_without_exposing_passwords(api, login):
    """Legitimate access: the user list returns only safe fields."""
    response = api.get("/users/v1", headers=login(NAME1))

    assert response.status_code == 200
    users = response.json()["users"]
    assert {u["username"] for u in users} >= {i.username for i in ALL}
    for user in users:
        assert set(user) == {"username", "email"}, f"Unexpected fields: {user}"


@pytest.mark.xfail(
    raises=AssertionError,
    strict=True,
    reason="F-02: debug endpoint is open to anonymous users",
)
def test_debug_endpoint_requires_authentication(api):
    """The debug endpoint must not answer requests that carry no token."""
    response = api.get("/users/v1/_debug")  # no Authorization header
    assert response.status_code in (401, 403, 404), (
        f"Debug endpoint is open to anonymous users (status {response.status_code})"
    )


@pytest.mark.xfail(
    raises=AssertionError,
    strict=True,
    reason="F-02: debug endpoint returns user passwords",
)
def test_debug_endpoint_does_not_leak_passwords(api):
    """No endpoint may return user passwords in its response."""
    response = api.get("/users/v1/_debug")
    assert "password" not in response.text, "Passwords are exposed in the response"
