# Phase 4 Verification — Start, Log, Finish, and Discard Workouts

**Plan:** `docs/plans/strengthtrack-plan.md`, Phase 4 · **PRD sections:** 9.1 (set validation), 9.2 (finish), workout-session stories (start, log, finish, discard)

## Environment

- Windows 11, Python 3.14.7, Django 6.1.4, uv 0.12.7, Ruff (dev dependency)
- Headless Google Chrome (installed version) for the layout and htmx checks
- Automated checks run by Claude Code on December 3, 2026

## Automated Results (actual)

| Check | Command | Result |
|---|---|---|
| Test suite | `uv run python manage.py test` | **82 tests, OK** (64 from Phases 1–3, 18 new) |
| System check | `uv run python manage.py check` | No issues (0 silenced) |
| Migrations in sync | `uv run python manage.py makemigrations --check --dry-run` | No changes detected |
| Ruff lint | `uv run ruff check .` | All checks passed |
| Ruff format | `uv run ruff format --check .` | 41 files already formatted |

### TDD cycles

| Behavior | RED (before implementation) | GREEN |
|---|---|---|
| Start copies a template into an independent session; one active workout (service and database); archived exercises block the start | `AssertionError: Lists differ: [] != [<Exercise: Barbell Bench Press>, <Exercise: Back Squat>]` (nothing was copied) | Passed; full suite 65 tests OK |
| Autosave validation and checking sets | 11 failures: every invalid weight, reps, and RPE autosave was accepted (`200 != 422` or the message was missing), and checking an empty set succeeded (`200 != 422`) | Passed; full suite 67 tests OK |
| Finish needs a checked set and keeps only checked sets | `AssertionError: '/history/1/' != '/sessions/1/'` (a workout with nothing checked was finished anyway) | Passed; full suite 68 tests OK |

### Where each rule is enforced

SQLite does not enforce a `CharField`'s `max_length` or a `DecimalField`'s `decimal_places`, so those limits are listed as form-only.

| Rule | Server-side validation (form or service) | Database constraint |
|---|---|---|
| Weight 0–9,999.99 lb (0 allowed for bodyweight) | Yes (`SetFieldForm`) | Yes (`set_weight_0_to_9999_99`) |
| Weight at most 2 decimal places | Yes | No |
| Reps whole number 1–100 | Yes | Yes (`set_reps_1_to_100`) |
| RPE 1–10 | Yes | Yes (`set_rpe_1_to_10`) |
| RPE in 0.5 steps; RPE optional | Yes | No (steps); blank allowed in both |
| Checking a set needs weight and reps | Yes (`toggle_set`) | Yes (`set_checked_has_weight_reps_and_order`) |
| A checked set can't lose its weight or reps | Yes (`save_set_field`) | Yes (same constraint) |
| Check order only on checked sets, and always on them | Set by `toggle_set` | Yes (same constraint) |
| One active workout per user (template or empty) | Yes (`_create_session`) | Yes (`one_active_session_per_user`, partial unique) |
| No exercise twice in a workout | Copied from a valid template | Yes (`session_exercise_unique`) |
| Copied targets valid (reps both-or-neither 1–100, RPE both-or-neither 1–10, low ≤ high) | Copied from a valid template | Yes (`session_reps_target_valid`, `session_rpe_target_valid`) |
| Workout name required, ≤ 100 characters | Yes (`WorkoutNameForm`) | No (SQLite does not enforce the length) |
| Finishing needs a checked set; cleanup and renumbering | Yes (`finish_session`, one transaction) | No |
| Own sessions, sets, and templates only; active workout only for logging endpoints | Yes (scoped lookups → 404) | No |

### Other checks by Claude

- **Fast entry harness** (headless Chrome, the real workout markup with vendored htmx 2.0.11, against the dev server):
  - Weight and reps typed and ✓ tapped in the same instant: the requests ran in order (`set-update` 200, `set-update` 200, `set-check` 200). The row turned green with 185 × 5 and no error.
  - The checked set's weight changed to 190 and Finish confirmed in the same instant: `set-update` 200 ran before `finish` (200 with `HX-Redirect /history/2/`). The stored set was 190 × 5 and the completed page showed "190 × 5".
  - On the harness's first run, its "190 × 5" check reported false. The cause was the harness page itself, which had no `<meta charset>`, so its own "×" was misread; the data and page bytes were correct (UTF-8 `190 × 5`). After the harness was fixed, the run above passed.
- **360 px screenshots** (headless Chrome): the active workout with one checked set, and the template list with the Resume card. Neither page scrolls sideways. Two fixes were made from the screenshots (see Corrections).
- The temporary `harness@example.com` account was deleted afterwards (with its template and workouts), the dev server was stopped, and the harness files were removed from `static/`. The cleanup also cleared all login sessions in the local development database, so any browser logged in to the dev server must log in again.

## Corrections

- **Reps placeholder looked like a saved value:** the target reps shown as a placeholder were as bright as typed values. Placeholders are now dimmed.
- **Disabled "Start an empty workout" looked enabled:** a disabled style was added for that button style.
- **Archive dialog wording:** it now says "used in a template or workout". The Phase 2 test's expected text was updated to match (a mechanical change; it still asserts the same behavior).
- **Phase 3 records:** `docs/verification/phase-3.md` and the Session 10 table said the database enforces the template name's length. SQLite does not, so both now say "No".

## Manual Browser Verification (user)

**Performed by the user, December 3, 2026.** Phase 4 approved as complete.

| Check | Result |
|---|---|
| 1. Start a workout from a template; Resume card and disabled Start buttons on the list | Pass |
| 2. Autosave and input validation (inline errors; saved values kept) | Pass |
| 3. Checking and unchecking sets | Pass |
| 4. Resuming the active workout after logging out and back in | Pass |
| 5. Finish: refused with nothing checked, Cancel changes nothing, only checked sets kept | Pass |
| 6. Discard without affecting saved templates | Pass |
| 7. Mobile layout at 360 px with no horizontal scrolling | Pass |
| Two-account privacy check (another user's `/sessions/<id>/` and `/history/<id>/`) | **Not manually verified** (not among the checks the user reported). Covered by the passing automated tests in `training/tests/test_sessions.py` (`OwnershipTests`, `FinishedSessionTests`). |

**Issues found:** none. No corrections were needed after manual verification.

**Status:** Phase 4 complete.
