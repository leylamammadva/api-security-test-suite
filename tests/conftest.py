"""Shared fixtures for the API security tests.

The target URL can be overridden with the VAMPI_URL environment variable.
"""

import os
from collections.abc import Iterator

import pytest
import requests
from identities import Identity

BASE_URL = os.environ.get("VAMPI_URL", "http://localhost:5000").rstrip("/")
TIMEOUT = 10  # seconds, applied to every request
RESET_ATTEMPTS = 5


class ApiClient:
    """Thin wrapper around requests that adds the base URL and a timeout."""

    def __init__(self, base_url: str, timeout: float = TIMEOUT) -> None:
        self.base_url = base_url
        self.timeout = timeout
        self.session = requests.Session()

    def request(self, method: str, path: str, **kwargs) -> requests.Response:
        kwargs.setdefault("timeout", self.timeout)
        return self.session.request(method, f"{self.base_url}{path}", **kwargs)

    def get(self, path: str, **kwargs) -> requests.Response:
        return self.request("GET", path, **kwargs)

    def post(self, path: str, **kwargs) -> requests.Response:
        return self.request("POST", path, **kwargs)

    def put(self, path: str, **kwargs) -> requests.Response:
        return self.request("PUT", path, **kwargs)

    def delete(self, path: str, **kwargs) -> requests.Response:
        return self.request("DELETE", path, **kwargs)


@pytest.fixture(autouse=True)
def target_api_ready():
    """Reset VAmPI's database before every test, or stop if it is unreachable.

    Resetting keeps tests independent: a test that modifies data (e.g. a
    password change) cannot affect the tests that run after it.
    """
    # VAmPI gives each seed book a random title ("bookTitle" + 0..99). When two
    # titles collide, the reset fails with a 500, so retry a few times.
    for _ in range(RESET_ATTEMPTS):
        try:
            response = requests.get(f"{BASE_URL}/createdb", timeout=TIMEOUT)
        except (requests.exceptions.ConnectionError, requests.exceptions.Timeout):
            pytest.exit(
                f"VAmPI is not reachable at {BASE_URL}. Start it with Docker first "
                "(see README) or set VAMPI_URL.",
                returncode=2,
            )
        if response.status_code == 200:
            return
    pytest.exit(
        f"Resetting VAmPI failed {RESET_ATTEMPTS} times (last status {response.status_code}).",
        returncode=2,
    )


@pytest.fixture
def api() -> Iterator[ApiClient]:
    """HTTP client for the target API."""
    client = ApiClient(BASE_URL)
    yield client
    client.session.close()


@pytest.fixture
def login(api):
    """Return a function that logs in (with an Identity or username/password)
    and gives back the Authorization header."""

    def _login(user: Identity | str, password: str | None = None) -> dict[str, str]:
        if isinstance(user, Identity):
            username, password = user.username, user.password
        else:
            username = user
        response = api.post(
            "/users/v1/login",
            json={"username": username, "password": password},
        )
        if response.status_code != 200 or "auth_token" not in response.text:
            pytest.fail(
                f"Login as {username!r} failed (status {response.status_code}): {response.text}"
            )
        return {"Authorization": f"Bearer {response.json()['auth_token']}"}

    return _login
