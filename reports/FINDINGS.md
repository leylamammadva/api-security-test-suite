# Findings

## Scope and methodology

| Item | Details |
|---|---|
| Target | [VAmPI](https://github.com/erev0s/VAmPI), an intentionally vulnerable REST API |
| Environment | Local Docker container (`erev0s/vampi`), bound to `127.0.0.1:5000` |
| Testing period | 8–9 November 2026 |
| Approach | Grey-box: API documentation and test accounts (`name1`, `name2`) available |
| Reference | OWASP API Security Top 10 (2023), CWE, CVSS v3.1 |
| Tools | Python `requests` (manual proofs of concept in `poc/`), `pytest` (automated regression tests in `tests/`) |

Each finding was first reproduced manually, then covered by an automated test
that asserts the *secure* behaviour and is marked as an expected failure until
the vulnerability is fixed.

### Severity rating

- **CVSS v3.1 base score** describes the technical severity of each finding in
  isolation.
- **Severity** is the contextual risk rating used for prioritization (see
  [RISK_SUMMARY.md](RISK_SUMMARY.md)). It can be higher than the CVSS rating
  because VAmPI allows open self-registration: any attacker can obtain the
  low-privileged account that CVSS counts as a prerequisite (`PR:L`), and
  several findings can be chained into a full compromise.

## Summary

| ID | Title | Severity | CVSS v3.1 |
|---|---|---|---|
| [F-01](#f-01-broken-object-level-authorization-on-get-booksv1book_title) | Broken Object Level Authorization on `GET /books/v1/{book_title}` | High | 6.5 |
| [F-02](#f-02-unauthenticated-debug-endpoint-exposes-user-credentials) | Unauthenticated debug endpoint exposes user credentials | Critical | 9.1 |
| [F-03](#f-03-mass-assignment-allows-self-registration-as-administrator) | Mass assignment allows self-registration as administrator | Critical | 9.1 |
| [F-04](#f-04-sql-injection-on-get-usersv1username) | SQL Injection on `GET /users/v1/{username}` | Critical | 6.5 |
| [F-05](#f-05-unauthorized-password-change-leads-to-account-takeover) | Unauthorized password change leads to account takeover | Critical | 8.1 |
| [F-06](#f-06-user-enumeration-through-login-error-messages) | User enumeration through login error messages | Medium | 5.3 |

---

## F-01: Broken Object Level Authorization on GET /books/v1/{book_title}

| Field | Value |
|---|---|
| Severity | High |
| OWASP API Top 10 (2023) | API1: Broken Object Level Authorization |
| CVSS v3.1 | 6.5 (Medium) `CVSS:3.1/AV:N/AC:L/PR:L/UI:N/S:U/C:H/I:N/A:N` |
| CWE | CWE-639: Authorization Bypass Through User-Controlled Key |
| Endpoint | `GET /books/v1/{book_title}` |
| Status | Reproduced |

### Description

The endpoint returns any book, including its `secret` field, to any
authenticated user. It does not check whether the requesting user owns the
book.

### Impact

A user can read confidential data that belongs to other users (including
the admin) by changing the `book_title` value in the request.

### Steps to reproduce

1. Log in as `name1` via `POST /users/v1/login` and obtain the token.
2. Call `GET /books/v1` and pick a book owned by another user
   (e.g. `bookTitle5`, owner `name2`).
3. Call `GET /books/v1/bookTitle5` with the `name1` token.

### Evidence

- Expected: `403 Forbidden` (or `404 Not Found`)
- Actual: `200 OK` with the response body
  `{"book_title": "bookTitle5", "owner": "name2", "secret": "secret for bookTitle5"}`

Script: `poc/bola_manual.py`

### Recommendation

- Compare the authenticated user (from the token) with the book owner on the
  server for every request.
- Return `403` or `404` if they do not match.
- Add an automated authorization test for this endpoint.

---

## F-02: Unauthenticated debug endpoint exposes user credentials

| Field | Value |
|---|---|
| Severity | Critical |
| OWASP API Top 10 (2023) | API3: Broken Object Property Level Authorization (excessive data exposure) |
| CVSS v3.1 | 9.1 (Critical) `CVSS:3.1/AV:N/AC:L/PR:N/UI:N/S:U/C:H/I:H/A:N` |
| CWE | CWE-306: Missing Authentication for Critical Function; CWE-200: Exposure of Sensitive Information |
| Endpoint | `GET /users/v1/_debug` |
| Status | Reproduced |

### Description

The endpoint returns the full list of users, including their passwords,
to anyone. It requires no authentication and no token.

### Impact

An anonymous attacker can obtain valid credentials for every user (including
the admin) with a single request and take over all accounts. Because the
passwords are returned in readable form, users who reuse them on other
services are also at risk.

### Steps to reproduce

1. Send `GET http://localhost:5000/users/v1/_debug` without any
   `Authorization` header.
2. Read the `password` field of each user in the response.

### Evidence

- Expected: `401`, `403` or `404`, and no passwords in any response
- Actual: `200 OK` with usernames and passwords of all users

Tests: `tests/test_data_exposure.py`

### Recommendation

- Remove the debug endpoint from production builds, or restrict it to
  authenticated administrators.
- Never return password fields in API responses.
- Store passwords only as salted hashes (e.g. bcrypt or Argon2).
- Review all endpoints for unintended data in responses.

---

## F-03: Mass assignment allows self-registration as administrator

| Field | Value |
|---|---|
| Severity | Critical |
| OWASP API Top 10 (2023) | API3: Broken Object Property Level Authorization (mass assignment) |
| CVSS v3.1 | 9.1 (Critical) `CVSS:3.1/AV:N/AC:L/PR:N/UI:N/S:U/C:H/I:H/A:N` |
| CWE | CWE-915: Improperly Controlled Modification of Dynamically-Determined Object Attributes |
| Endpoint | `POST /users/v1/register` |
| Status | Reproduced |

### Description

The registration endpoint accepts and stores the `admin` field if the client
includes it in the request body. The server does not restrict which
properties a client may set.

### Impact

Any anonymous user can create an account with administrator privileges.
This is a privilege escalation: the attacker gains access to administrative
functionality without any prior access to the system.

### Steps to reproduce

1. Send `POST /users/v1/register` with the usual fields plus
   `"admin": true`.
2. Log in as the new user via `POST /users/v1/login`.
3. Call `GET /me` with the returned token and read the `admin` field.

### Evidence

- Expected: `"admin": false` (the extra field is ignored)
- Actual: `"admin": true`

Script: `poc/mass_assignment_manual.py`
Test: `tests/test_mass_assignment.py`

### Recommendation

- Accept only an explicit allow-list of fields on registration
  (`username`, `password`, `email`).
- Set sensitive properties such as `admin` on the server side only.
- Do not bind request bodies directly to database models.

---

## F-04: SQL Injection on GET /users/v1/{username}

| Field | Value |
|---|---|
| Severity | Critical |
| OWASP API Top 10 (2023) | API8: Security Misconfiguration (injection; listed separately as API8:2019 Injection) |
| CVSS v3.1 | 6.5 (Medium) `CVSS:3.1/AV:N/AC:L/PR:L/UI:N/S:U/C:H/I:N/A:N` |
| CWE | CWE-89: Improper Neutralization of Special Elements used in an SQL Command (SQL Injection) |
| Endpoint | `GET /users/v1/{username}` |
| Status | Reproduced |

### Description

The `username` path parameter is concatenated directly into the SQL query
used to look up a user, without sanitization or parameterization. An
attacker can inject SQL syntax to alter the query's logic.

### Impact

A classic `' OR '1'='1` payload makes the query's WHERE clause always true.
This allows an attacker to retrieve data for arbitrary users without
knowing a valid username, and is a common entry point for further database
compromise (e.g. extracting all user records, including password hashes,
depending on the underlying query and database permissions).

### Steps to reproduce

1. Log in and obtain a token.
2. Call `GET /users/v1/doesnotexist123` (a username that does not exist)
   and confirm a `404` response.
3. Call `GET /users/v1/doesnotexist123' OR '1'='1` with the same token.

### Evidence

- Expected: `404 Not Found` (no such user)
- Actual: `200 OK` with another user's data:
  `{"username": "name1", "email": "mail1@mail.com"}`

Script: `poc/sqli_manual.py`
Test: `tests/test_sqli.py`

### Recommendation

- Use parameterized queries or an ORM with proper escaping (e.g.
  SQLAlchemy's query builder) instead of string concatenation.
- Never build SQL queries by inserting raw user input into the query
  string.
- Add input validation on the `username` parameter (e.g. allowed
  character set).

---

## F-05: Unauthorized password change leads to account takeover

| Field | Value |
|---|---|
| Severity | Critical |
| OWASP API Top 10 (2023) | API1: Broken Object Level Authorization |
| CVSS v3.1 | 8.1 (High) `CVSS:3.1/AV:N/AC:L/PR:L/UI:N/S:U/C:H/I:H/A:N` |
| CWE | CWE-639: Authorization Bypass Through User-Controlled Key; CWE-284: Improper Access Control |
| Endpoint | `PUT /users/v1/{username}/password` |
| Status | Reproduced |

### Description

The endpoint changes the password of the user named in the URL path. It
does not check whether the authenticated user (from the token) is the same
as the user being modified.

### Impact

Any authenticated user can change any other user's password, including the
admin's, and then log in as that user. This is a full account takeover:
the legitimate owner is locked out and the attacker gains complete control
of the account.

### Steps to reproduce

1. Log in as `name2` via `POST /users/v1/login` and obtain the token.
2. Call `PUT /users/v1/name1/password` with `{"password": "hacked123"}`,
   using name2's token.
3. Log in as `name1` with the new password `hacked123`.

### Evidence

- Expected: `401` or `403` (name2 may only change its own password)
- Actual: `204 No Content` (password changed), followed by a successful
  `200 OK` login as `name1` using the attacker-chosen password

Script: `poc/auth_manual.py`
Test: `tests/test_auth.py`

### Recommendation

- Compare the authenticated user (from the token) with the `{username}` in
  the URL on every request to this endpoint.
- Return `403` if they do not match.
- Require the current password (re-authentication) before allowing a
  password change, even for the account owner.
- Add an automated authorization test for every endpoint that modifies
  user data.

---

## F-06: User enumeration through login error messages

| Field | Value |
|---|---|
| Severity | Medium |
| CVSS v3.1 | 5.3 (Medium) `CVSS:3.1/AV:N/AC:L/PR:N/UI:N/S:U/C:L/I:N/A:N` |
| OWASP API Top 10 (2023) | API2: Broken Authentication |
| CWE | CWE-204: Observable Response Discrepancy |
| Endpoint | `POST /users/v1/login` |
| Status | Reproduced |

### Description

A failed login returns a different message depending on whether the username
exists. The response for an existing user with a wrong password differs from
the response for an unknown username. Both failures also return `200 OK`
instead of `401 Unauthorized`.

### Impact

An anonymous attacker can build a list of valid usernames by sending login
requests. The list makes password guessing and credential stuffing far more
effective, especially combined with the missing rate limiting on the login
endpoint and the other findings in this report.

### Steps to reproduce

1. Send `POST /users/v1/login` with `{"username": "name1", "password": "wrongpassword"}`.
2. Send `POST /users/v1/login` with `{"username": "doesnotexist123", "password": "wrongpassword"}`.
3. Compare the two responses.

### Evidence

- Expected: identical generic responses, e.g. `401` with
  `"Username or password incorrect"`, for both requests
- Actual: `200 OK` with `"Password is not correct for the given username."`
  for the existing user, and `200 OK` with `"Username does not exist"` for the
  unknown one

Script: `poc/user_enum_manual.py`
Test: `tests/test_user_enumeration.py`

### Recommendation

- Return one generic message and the same status code (`401`) for every
  failed login.
- Keep response timing similar for both cases (e.g. always compare against a
  password hash, even for unknown users).
- Add rate limiting and account lockout or progressive delays on the login
  endpoint.
