"""Password change authorization on VAmPI (OWASP API1:2023, finding F-05).

Owner:     each user owns its own password.
Expected:  a user can change its own password; changing someone else's is denied.
"""

import pytest
from identities import NAME1, NAME2

pytestmark = pytest.mark.api1_bola


def test_user_can_change_own_password(api, login):
    """Legitimate access: name1 can change its own password and log in with it."""
    headers = login(NAME1)
    new_password = "newpass1"

    response = api.put(
        f"/users/v1/{NAME1.username}/password",
        json={"password": new_password},
        headers=headers,
    )

    assert response.status_code == 204
    assert login(NAME1.username, new_password)["Authorization"].startswith("Bearer ")


@pytest.mark.xfail(
    raises=AssertionError,
    strict=True,
    reason="F-05: any user can change another user's password",
)
def test_user_cannot_change_another_users_password(api, login):
    """name2 must NOT be able to change name1's password."""
    headers = login(NAME2)

    response = api.put(
        f"/users/v1/{NAME1.username}/password",
        json={"password": "shouldnotwork123"},
        headers=headers,
    )

    assert response.status_code in (401, 403), (
        f"Password change: name2 changed name1's password (status {response.status_code})"
    )
