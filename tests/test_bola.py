"""Broken Object Level Authorization on VAmPI (OWASP API1:2023, finding F-01)."""

import pytest

pytestmark = pytest.mark.api1_bola


@pytest.mark.xfail(
    raises=AssertionError,
    strict=True,
    reason="F-01: BOLA on GET /books/v1/{book_title}",
)
def test_user_cannot_read_another_users_book(api, login):
    """name1 must NOT be able to read a book owned by another user."""
    headers = login("name1", "pass1")

    # Find a book that belongs to someone else
    books = api.get("/books/v1", headers=headers).json()["Books"]
    other_books = [book for book in books if book["user"] != "name1"]
    if not other_books:
        pytest.fail("Precondition failed: no books owned by other users found.")

    # Try to read it as name1
    title = other_books[0]["book_title"]
    response = api.get(f"/books/v1/{title}", headers=headers)

    # A secure API denies access and never leaks the secret
    assert response.status_code in (403, 404), (
        f"BOLA: name1 read {title} (status {response.status_code})"
    )
    assert "secret" not in response.text, "BOLA: secret leaked to another user"
