"""SQL injection on VAmPI (OWASP API8:2023, finding F-04)."""

import pytest

pytestmark = pytest.mark.api8_injection


@pytest.mark.xfail(
    raises=AssertionError,
    strict=True,
    reason="F-04: SQL injection on GET /users/v1/{username}",
)
def test_username_lookup_is_not_vulnerable_to_sql_injection(api, login):
    """A classic ' OR '1'='1 payload must not return another user's data."""
    headers = login("name1", "pass1")

    payload = "doesnotexist123' OR '1'='1"
    response = api.get(f"/users/v1/{payload}", headers=headers)

    assert response.status_code == 404, (
        f"SQL injection: payload returned status {response.status_code} "
        f"instead of 404 (body: {response.text})"
    )
