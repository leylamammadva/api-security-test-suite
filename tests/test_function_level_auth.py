"""Function-level authorization on VAmPI (OWASP API5:2023).

Owner:     only the admin may delete user accounts (DELETE /users/v1/{username}).
Expected:  the admin can delete a user; a regular user is denied.
VAmPI enforces this correctly, so these tests pass and guard against regressions.
"""

import pytest
from identities import ADMIN, NAME1, NAME2

pytestmark = pytest.mark.api5_bfla


def test_admin_can_delete_user(api, login):
    """Legitimate access: the admin can delete a user account."""
    response = api.delete(f"/users/v1/{NAME2.username}", headers=login(ADMIN))

    assert response.status_code == 200
    assert api.get(f"/users/v1/{NAME2.username}", headers=login(NAME1)).status_code == 404


def test_regular_user_cannot_delete_user(api, login):
    """A regular user must not be able to delete another account."""
    response = api.delete(f"/users/v1/{NAME2.username}", headers=login(NAME1))

    assert response.status_code in (401, 403)
    assert api.get(f"/users/v1/{NAME2.username}", headers=login(NAME1)).status_code == 200
