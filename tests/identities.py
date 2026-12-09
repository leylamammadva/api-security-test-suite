"""Test identities and the permissions each one is expected to have.

These are the accounts that VAmPI creates on GET /createdb. Every
authorization test uses them in pairs: the *owner* of a resource must keep
legitimate access, and a *different* user must be denied. Testing both sides
ensures that a fix closes the vulnerability without breaking the normal
workflow (e.g. by denying everyone).
"""

from dataclasses import dataclass


@dataclass(frozen=True)
class Identity:
    username: str
    password: str
    email: str
    is_admin: bool
    expected_permissions: tuple[str, ...]


NAME1 = Identity(
    username="name1",
    password="pass1",
    email="mail1@mail.com",
    is_admin=False,
    expected_permissions=(
        "read and update its own profile and password",
        "read the secret of its own book",
        "list users and book titles (no secrets, no passwords)",
    ),
)

NAME2 = Identity(
    username="name2",
    password="pass2",
    email="mail2@mail.com",
    is_admin=False,
    expected_permissions=NAME1.expected_permissions,
)

ADMIN = Identity(
    username="admin",
    password="pass1",
    email="admin@mail.com",
    is_admin=True,
    expected_permissions=(
        *NAME1.expected_permissions,
        "delete user accounts",
    ),
)

ALL = (NAME1, NAME2, ADMIN)
