# API Security Test Suite

[![API security tests](https://github.com/leylamammadva/api-security-test-suite/actions/workflows/tests.yml/badge.svg)](https://github.com/leylamammadva/api-security-test-suite/actions/workflows/tests.yml)
![Python](https://img.shields.io/badge/python-3.10%2B-blue)
[![Code style: Ruff](https://img.shields.io/badge/code%20style-ruff-261230)](https://github.com/astral-sh/ruff)
[![License: MIT](https://img.shields.io/badge/license-MIT-green)](LICENSE)

Security assessment of an intentionally vulnerable REST API
([VAmPI](https://github.com/erev0s/VAmPI)) against the
**OWASP API Security Top 10 (2023)**. Every finding is reproduced manually,
documented with severity, CVSS v3.1 score, impact and remediation advice, and
covered by an automated regression test that runs in CI.

## Highlights

- **6 findings** (4 Critical, 1 High, 1 Medium): BOLA, credential exposure,
  mass assignment, SQL injection, account takeover and user enumeration
- **Professional reporting**: per-finding reports with CWE and CVSS v3.1,
  a risk matrix, a prioritized remediation plan and an ISO/IEC 27001:2022
  Annex A control mapping
- **Automated regression tests** with `pytest` that assert the *secure*
  behaviour and flag when a vulnerability is fixed, paired with
  legitimate-access tests so a fix cannot break the normal workflow
- **CI pipeline** on GitHub Actions: Ruff linting, plus the full test suite
  against a fresh VAmPI container on every push and pull request

## Findings

| ID | Vulnerability | OWASP API Top 10 | Severity | CVSS v3.1 | Automated test |
|---|---|---|---|---|---|
| F-01 | Broken Object Level Authorization on `GET /books/v1/{book_title}` | API1:2023 | High | 6.5 | [`test_bola.py`](tests/test_bola.py) |
| F-02 | Unauthenticated debug endpoint exposes user credentials | API3:2023 | Critical | 9.1 | [`test_data_exposure.py`](tests/test_data_exposure.py) |
| F-03 | Mass assignment allows self-registration as administrator | API3:2023 | Critical | 9.1 | [`test_mass_assignment.py`](tests/test_mass_assignment.py) |
| F-04 | SQL Injection on `GET /users/v1/{username}` | API8:2023 | Critical | 6.5 | [`test_sqli.py`](tests/test_sqli.py) |
| F-05 | Unauthorized password change leads to account takeover | API1:2023 | Critical | 8.1 | [`test_auth.py`](tests/test_auth.py) |
| F-06 | User enumeration through login error messages | API2:2023 | Medium | 5.3 | [`test_user_enumeration.py`](tests/test_user_enumeration.py) |

Severity is the contextual risk rating used for prioritization; CVSS is the
base score of each finding in isolation. See the reports for the reasoning.

- Full details, reproduction steps and recommendations: [reports/FINDINGS.md](reports/FINDINGS.md)
- Risk matrix, remediation plan and ISO 27001 mapping: [reports/RISK_SUMMARY.md](reports/RISK_SUMMARY.md)

## Methodology

1. **Reconnaissance**: map the API's endpoints and roles from its documentation.
2. **Manual testing**: reproduce each issue with a small proof-of-concept
   script (`poc/`).
3. **Reporting**: document the finding with OWASP category, CWE, CVSS v3.1,
   evidence and remediation.
4. **Automation**: encode the secure behaviour as a `pytest` test so the
   check can be repeated on every change.

## Getting started

Requirements: Python 3.10+, Docker, Git.

1. Start the target API (bound to localhost only):

   ```bash
   docker run -d --name vampi -p 127.0.0.1:5000:5000 erev0s/vampi
   ```

2. Create a virtual environment and install dependencies:

   ```bash
   python -m venv venv
   # Windows
   venv\Scripts\activate
   # Linux / macOS
   source venv/bin/activate

   pip install -r requirements-dev.txt
   ```

3. Run the tests:

   ```bash
   pytest -v                    # all tests
   pytest -v -m api1_bola       # one OWASP category
   ```

   The target defaults to `http://localhost:5000`; set `VAMPI_URL` to test
   another address.

4. Optionally, run a manual proof of concept or the linter:

   ```bash
   python poc/bola_manual.py
   ruff check . && ruff format --check .
   ```

### Reading the results

Expected result: **10 passed, 7 xfailed**.

- **Passed**: legitimate-access tests. They prove that the normal workflow
  works (an owner can read its own book, a user can change its own password,
  the admin can delete users, ...).
- **XFAIL** (expected failure): vulnerability tests. Each asserts the
  *secure* behaviour, so a failing assertion proves that the vulnerability
  exists. They use `xfail(strict=True)`: once a vulnerability is fixed, the
  test passes and pytest reports `XPASS(strict)` as a failure, a signal to
  remove the marker and keep the test as a regression check.

A correct fix must turn the XFAIL tests green **without** breaking any of the
passing tests. This catches fixes that close a hole by denying everyone.

The suite resets VAmPI's database before every test, so tests are
independent, and stops with a clear message if the API is not reachable.

### Test identities and expected permissions

Authorization tests use the accounts that VAmPI seeds on `/createdb`, defined
with their expected permissions in [`tests/identities.py`](tests/identities.py).
Every check is tested from both sides: the owner keeps access, a different
user is denied.

| Action | Owner / allowed | Must be denied | Legitimate-access test | Denial test |
|---|---|---|---|---|
| Read a book's secret | the book's owner | any other user | `test_owner_can_read_own_book` | `test_user_cannot_read_another_users_book` (F-01) |
| Change a password | the account itself | any other user | `test_user_can_change_own_password` | `test_user_cannot_change_another_users_password` (F-05) |
| Delete a user | `admin` | `name1`, `name2` | `test_admin_can_delete_user` | `test_regular_user_cannot_delete_user` |
| Get admin rights | server-side only (`admin` seed) | self-registration | `test_registration_creates_regular_user` | `test_user_cannot_set_admin_flag_during_registration` (F-03) |
| Look up a user | any user, by exact name | injection payloads | `test_lookup_of_existing_user_returns_that_user` | `test_username_lookup_is_not_vulnerable_to_sql_injection` (F-04) |
| See user data | username and email only | passwords, debug data | `test_user_list_works_without_exposing_passwords` | `test_debug_endpoint_*` (F-02) |
| Log in | correct credentials | learning which usernames exist | `test_valid_credentials_return_token` | `test_failed_login_does_not_reveal_if_user_exists` (F-06) |

| Identity | Password | Role |
|---|---|---|
| `name1` | `pass1` | regular user, owns one book |
| `name2` | `pass2` | regular user, owns one book |
| `admin` | `pass1` | administrator, owns one book |

### Test markers

| Marker | OWASP category |
|---|---|
| `api1_bola` | API1:2023 Broken Object Level Authorization |
| `api2_broken_auth` | API2:2023 Broken Authentication |
| `api3_property_auth` | API3:2023 Broken Object Property Level Authorization |
| `api5_bfla` | API5:2023 Broken Function Level Authorization |
| `api8_injection` | API8:2023 Security Misconfiguration (injection) |

## Continuous integration

The [GitHub Actions workflow](.github/workflows/tests.yml) runs two jobs on
every push and pull request:

- **Lint**: `ruff check` and `ruff format --check`
- **Security tests**: starts VAmPI in Docker, runs the suite and uploads a
  JUnit test report as a build artifact

## Project structure

```
api-security-test-suite/
├── .github/workflows/tests.yml    # CI: lint + security tests
├── poc/                           # manual proofs of concept, one per finding
│   ├── auth_manual.py             #   F-05 unauthorized password change
│   ├── bola_manual.py             #   F-01 BOLA
│   ├── mass_assignment_manual.py  #   F-03 mass assignment
│   ├── sqli_manual.py             #   F-04 SQL injection
│   └── user_enum_manual.py        #   F-06 user enumeration
├── tests/                         # automated regression tests
│   ├── conftest.py                #   shared fixtures (API client, login, DB reset)
│   ├── identities.py              #   test accounts and their expected permissions
│   ├── test_auth.py
│   ├── test_bola.py
│   ├── test_data_exposure.py
│   ├── test_function_level_auth.py
│   ├── test_mass_assignment.py
│   ├── test_sqli.py
│   └── test_user_enumeration.py
├── reports/
│   ├── FINDINGS.md                # detailed vulnerability reports
│   └── RISK_SUMMARY.md            # risk matrix, remediation plan, control mapping
├── pyproject.toml                 # Ruff configuration
├── pytest.ini                     # pytest settings and markers
├── requirements.txt               # runtime dependencies (pinned)
├── requirements-dev.txt           # + development tools
└── LICENSE
```

## Responsible use

All testing was performed only against an intentionally vulnerable
application running locally for learning purposes. The techniques and
scripts in this repository must not be used against systems you do not own
or are not explicitly authorized to test.

## License

[MIT](LICENSE)
