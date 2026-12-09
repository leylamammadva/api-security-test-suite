"""User enumeration on VAmPI login (OWASP API2:2023, finding F-06).

Expected:  a correct login succeeds; every failed login gets the same generic
           answer, so an attacker cannot tell which usernames exist.
"""

import pytest
from identities import NAME1

pytestmark = pytest.mark.api2_broken_auth


def _login_attempt(api, username: str, password: str):
    return api.post("/users/v1/login", json={"username": username, "password": password})


def test_valid_credentials_return_token(api):
    """Legitimate access: correct credentials return an auth token."""
    response = _login_attempt(api, NAME1.username, NAME1.password)

    assert response.status_code == 200
    assert response.json()["auth_token"]


@pytest.mark.xfail(
    raises=AssertionError,
    strict=True,
    reason="F-06: login errors reveal whether a username exists",
)
def test_failed_login_does_not_reveal_if_user_exists(api):
    """Wrong password and unknown username must produce identical responses."""
    wrong_password = _login_attempt(api, NAME1.username, "wrongpassword")
    unknown_user = _login_attempt(api, "doesnotexist123", "wrongpassword")

    assert "auth_token" not in wrong_password.text
    assert "auth_token" not in unknown_user.text
    assert wrong_password.status_code == unknown_user.status_code
    assert wrong_password.json() == unknown_user.json(), (
        f"User enumeration: {wrong_password.json()} vs {unknown_user.json()}"
    )
