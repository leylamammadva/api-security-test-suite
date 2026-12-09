"""Mass assignment on VAmPI (OWASP API3:2023, finding F-03)."""

import uuid

import pytest

pytestmark = pytest.mark.api3_property_auth


@pytest.mark.xfail(
    raises=AssertionError,
    strict=True,
    reason="F-03: mass assignment allows self-registration as admin",
)
def test_user_cannot_set_admin_flag_during_registration(api, login):
    """A client-supplied "admin": true must be ignored during registration."""
    username = f"attacker{uuid.uuid4().hex[:8]}"
    password = "pass123"

    # Register with an extra field the client should never control
    register = api.post(
        "/users/v1/register",
        json={
            "username": username,
            "password": password,
            "email": f"{username}@mail.com",
            "admin": True,
        },
    )
    if register.status_code not in (200, 201):
        pytest.fail(f"Precondition failed: registration returned {register.status_code}")

    # Log in and read the account's own details
    headers = login(username, password)
    me = api.get("/me", headers=headers).json()

    assert me["data"]["admin"] is False, f"Mass assignment: {username} registered itself as admin"
