# Phase 1 Verification — Project Foundation and Accounts

**Plan:** `docs/plans/strengthtrack-plan.md`, Phase 1 · **PRD stories:** 1–7, 46 (shell), 47

## Environment

- Windows 11, Python 3.14.7, Django 6.1.4, uv 0.12.7, Ruff (dev dependency)
- Automated checks run by Claude Code on December 3, 2026

## Automated Results (actual)

| Check | Command | Result |
|---|---|---|
| Test suite | `uv run python manage.py test` | **22 tests, OK** (initial); **23 tests, OK** after the correction below |
| System check | `uv run python manage.py check` | No issues (0 silenced) |
| Migrations in sync | `uv run python manage.py makemigrations --check --dry-run` | No changes detected |
| Ruff lint | `uv run ruff check .` | All checks passed |
| Ruff format | `uv run ruff format --check .` | All files already formatted |
| Deployment check | `uv run python manage.py check --deploy` | 6 warnings, all expected for local-only HTTP use with the development defaults (HSTS, SSL redirect, insecure default secret key, secure cookies, DEBUG). Documented as known for local operation; no action in Phase 1 |

### TDD cycles

| Behavior | RED (before implementation) | GREEN |
|---|---|---|
| Case-insensitive emails | `AssertionError: Lists differ: ['Trent@example.com'] != ['trent@example.com']` | Passed |
| Login required except login and registration | 5 subtests failed: `AssertionError: 200 != 302` for /workout/, /history/, /exercises/, /accounts/, /accounts/delete/ (the middleware was removed temporarily to show this failure, then restored) | Passed |
| Account deletion requires the correct password | `AssertionError: None is not true` (no password error; the view never validated) | Passed |

### Other checks by Claude

- Bootstrap 5.3.9 CSS and JS bundle SHA-384 match the official hashes in the research doc. The vendored `htmx.min.js` is byte-identical to the file in the official npm `htmx.org@2.0.11` package, whose sha512 integrity matches the npm registry.
- Headless Chrome, 360 px frames: login, registration, Workout, Account, Delete account, and Change password all had `scrollWidth = clientWidth = 360` (no horizontal overflow), and the screenshots matched the Option A dark theme.
- The anonymous `/workout/` request redirected to `/accounts/login/?next=/workout/`. Static CSS and htmx were served with 200.
- The temporary account used for the visual check was deleted afterward.

## Manual Browser Verification (user)

**First pass (user, December 3, 2026):**

- **Issue found:** after deleting an account, the "Your account has been deleted." message did not appear on the login page. It appeared on the Workout page after signing in again.
- **Mobile layout:** reported as looking good.

**Final confirmation (user, December 3, 2026):** Phase 1 approved as complete.

| Check | Result |
|---|---|
| Core account functionality (register, login, logout, password change, account deletion, validation errors) | Pass |
| Mobile layout (device mode and phone) | Pass |
| Administrator access (`/admin/`, users by email) | Pass |
| Git: `git status --short` does not list `db.sqlite3`, `private_media/`, `.env`, or `.venv/` | Pass |
| Deletion-message correction | **Accepted based on the passing automated regression test. Not manually retested by the user.** |

**Status:** Phase 1 complete.

## Corrections

### Deletion message carried over into the next session (found during manual verification)

- **Cause:** the login and registration pages use `auth_base.html`, which replaces the base layout's whole `body` block, and the messages area lived inside that block. The login page therefore never rendered the message. Django's message storage keeps a message until a page renders it, so it was shown by the next page that included the messages area: the Workout tab after the next login.
- **Regression test (written first):** `test_deletion_message_shows_on_login_page_and_not_after_next_login` in `accounts/tests/test_delete_account.py`. It deletes an account, follows the redirect, and expects the message on the login page; then it logs in as another user and expects the Workout page **not** to contain the message.
  - **RED before the fix:** `AssertionError: False is not true : Couldn't find 'Your account has been deleted.' in the following response` (the login page response).
- **Fix:** moved the messages markup into a shared `templates/includes/messages.html`, included by both the app layout (`base.html`) and the auth layout (`auth_base.html`). The login page now shows the message, which also consumes it.
- **Re-run after the fix:** 23 tests OK; `manage.py check` no issues; `makemigrations --check` no changes; `ruff check` all checks passed; `ruff format --check` all files formatted.
