"""Broken Object Level Authorization on VAmPI (OWASP API1:2023, finding F-01).

Owner:     each seed user owns one book (random title, e.g. bookTitle42).
Expected:  the owner can read the book's secret; any other user is denied.
"""

import pytest
from identities import NAME1

pytestmark = pytest.mark.api1_bola


def _books_by_owner(api, headers):
    books = api.get("/books/v1", headers=headers).json()["Books"]
    own = [b for b in books if b["user"] == NAME1.username]
    others = [b for b in books if b["user"] != NAME1.username]
    if not own or not others:
        pytest.fail(f"Precondition failed: unexpected seed books {books}")
    return own[0]["book_title"], others[0]["book_title"]


def test_owner_can_read_own_book(api, login):
    """Legitimate access: name1 can read the secret of its own book."""
    headers = login(NAME1)
    own_title, _ = _books_by_owner(api, headers)

    response = api.get(f"/books/v1/{own_title}", headers=headers)

    assert response.status_code == 200
    body = response.json()
    assert body["owner"] == NAME1.username
    assert body["secret"]


@pytest.mark.xfail(
    raises=AssertionError,
    strict=True,
    reason="F-01: BOLA on GET /books/v1/{book_title}",
)
def test_user_cannot_read_another_users_book(api, login):
    """name1 must NOT be able to read a book owned by another user."""
    headers = login(NAME1)
    _, other_title = _books_by_owner(api, headers)

    response = api.get(f"/books/v1/{other_title}", headers=headers)

    # A secure API denies access and never leaks the secret
    assert response.status_code in (403, 404), (
        f"BOLA: name1 read {other_title} (status {response.status_code})"
    )
    assert "secret" not in response.text, "BOLA: secret leaked to another user"
