# Spec: Registration

## Overview
Turn the static `/register` page into a working sign-up flow. Today `GET /register`
only renders a form whose `POST` has no handler. This step accepts the form
submission, validates the input, hashes the password with werkzeug, stores the new
user in the `users` table, and redirects to the sign-in page with a success message.
It is the first feature to write user data, and it builds directly on the data layer
from Step 1. Logging in and session handling are **not** part of this step (Step 3);
after registering, the user is sent to `/login` to sign in.

## Depends on
- **Step 1 — Database setup:** `users` table (with `UNIQUE` email), `get_db()`,
  `init_db()`, `seed_db()` in `database/db.py`.

## Routes
- `GET /register` — render the empty registration form — public
- `POST /register` — validate input, create the user, flash a success message and
  redirect to `login` (on success), or re-render the form with an error (on failure) — public

Both are handled by the existing `register()` view, changed to
`@app.route("/register", methods=["GET", "POST"])`. The endpoint name stays `register`.

## Database changes
No database changes. The existing `users` table already has `name`, `email UNIQUE`,
`password_hash` and `created_at`.

New helper functions in `database/db.py`:
- `get_user_by_email(email)` — returns the `sqlite3.Row` for that email, or `None`.
- `create_user(name, email, password)` — hashes `password` with
  `generate_password_hash`, inserts the row with a parameterised query, commits, and
  returns the new user's `id`. On a duplicate email (`sqlite3.IntegrityError`) it
  returns `None` instead of raising. Always closes the connection.

## Templates
- **Create:** none
- **Modify:**
  - `templates/register.html`
    - `action="/register"` → `action="{{ url_for('register') }}"`
    - Keep the submitted `name` and `email` in the form after a validation error
      (`value="{{ name or '' }}"`, `value="{{ email or '' }}"`). Never refill the password.
    - Add `minlength="8"` to the password input (the server check stays authoritative).
  - `templates/login.html`
    - Show flashed messages above the form (e.g. "Account created. Please sign in."),
      using a new `.auth-success` class. Do not change the login form itself (Step 3).

## Files to change
- `app.py` — set `app.secret_key` (needed by `flash`), allow `POST` on `register()`,
  add validation and the flash + redirect, and import `request`, `redirect`, `url_for`
  and `flash` from flask, plus `create_user` from `database.db`
- `database/db.py` — add `get_user_by_email()` and `create_user()`
- `templates/register.html` — as above
- `templates/login.html` — flash message display
- `static/css/style.css` — add `.auth-success` styled like `.auth-error`, using
  `var(--accent-light)` / `var(--accent)` / `var(--border)`

## Files to create
- `tests/test_register.py` — pytest tests for the registration route and the DB helpers

## New dependencies
No new dependencies. Uses `flask` and `werkzeug.security`, both already in
`requirements.txt`.

## Rules for implementation
- No SQLAlchemy or ORMs
- Parameterised queries only (`?` placeholders), never f-strings or `%` in SQL
- Passwords hashed with werkzeug (`generate_password_hash`); never store or log plain text
- Use CSS variables — never hardcode hex values (including the new `.auth-success` rule)
- All templates extend `base.html`
- All DB access lives in `database/db.py`; `register()` only validates, calls the
  helper, and renders or redirects
- Use `url_for()` for every internal link and redirect
- `app.secret_key` is read from the `SECRET_KEY` environment variable, falling back to
  a clearly labelled dev-only value. Keep the app on port 5001.
- Validation, in this order, with one clear error message each:
  1. Name, email and password are all present after `.strip()` (the password is not stripped)
  2. Email looks valid (contains a single `@` with text either side and a `.` in the domain)
  3. Password is at least 8 characters
  4. Email is not already registered
- Normalise the email with `.strip().lower()` before checking and storing it
- Do not log the user in or touch `session`; that is Step 3
- Do not implement any other stub routes (`/logout`, `/profile`, expenses)

## Definition of done
- [ ] `GET /register` renders the form with no error shown
- [ ] Submitting valid details creates exactly one new row in `users`, with a
      werkzeug hash in `password_hash` (not the plain password)
- [ ] After a successful registration the browser lands on `/login` and sees
      "Account created. Please sign in."
- [ ] The stored email is lowercased and trimmed (`  New@Example.com ` → `new@example.com`)
- [ ] Registering with `demo@spendly.com` (in any letter case) shows an
      "already registered" error and adds no row
- [ ] An empty name, email or password shows an error and adds no row
- [ ] An invalid email such as `nitish@` shows an error and adds no row
- [ ] A password shorter than 8 characters shows an error and adds no row
- [ ] After any error, the name and email fields keep what the user typed and the
      password field is empty
- [ ] `register.html` has no hardcoded URLs; the form posts via `url_for('register')`
- [ ] No hex colours were added to the CSS; `.auth-success` uses variables only
- [ ] `pytest` passes, including the new `tests/test_register.py` and the existing `tests/test_db.py`
- [ ] `python app.py` starts on port 5001 without errors
