"""Mass assignment on VAmPI (OWASP API3:2023, finding F-03).

Expected:  anyone can register a regular account; the admin flag can only be
           set by the server, never by the client.
"""

import uuid

import pytest
from identities import ADMIN

pytestmark = pytest.mark.api3_property_auth


def _register(api, **extra):
    username = f"user{uuid.uuid4().hex[:8]}"
    password = "pass123"
    response = api.post(
        "/users/v1/register",
        json={"username": username, "password": password, "email": f"{username}@mail.com", **extra},
    )
    if response.status_code != 200 or response.json().get("status") != "success":
        pytest.fail(f"Precondition failed: registration returned {response.text}")
    return username, password


def test_registration_creates_regular_user(api, login):
    """Legitimate access: a normal registration creates a non-admin account."""
    username, password = _register(api)

    me = api.get("/me", headers=login(username, password)).json()

    assert me["data"]["username"] == username
    assert me["data"]["admin"] is False


def test_seed_admin_has_admin_flag(api, login):
    """The documented admin identity really is an administrator."""
    me = api.get("/me", headers=login(ADMIN)).json()
    assert me["data"]["admin"] is True


@pytest.mark.xfail(
    raises=AssertionError,
    strict=True,
    reason="F-03: mass assignment allows self-registration as admin",
)
def test_user_cannot_set_admin_flag_during_registration(api, login):
    """A client-supplied "admin": true must be ignored during registration."""
    username, password = _register(api, admin=True)

    me = api.get("/me", headers=login(username, password)).json()

    assert me["data"]["admin"] is False, f"Mass assignment: {username} registered itself as admin"
