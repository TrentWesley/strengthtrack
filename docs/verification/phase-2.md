# Phase 2 Verification — Exercise Library and Custom Exercises

**Plan:** `docs/plans/strengthtrack-plan.md`, Phase 2 · **PRD stories:** 8–16, 17 (records and recent workouts show "—" until Phase 6)

## Environment

- Windows 11, Python 3.14.7, Django 6.1.4, uv 0.12.7, Ruff (dev dependency)
- Automated checks run by Claude Code on December 3, 2026

## Automated Results (actual)

| Check | Command | Result |
|---|---|---|
| Test suite | `uv run python manage.py test` | **44 tests, OK** (23 from Phase 1, 21 new) |
| System check | `uv run python manage.py check` | No issues (0 silenced) |
| Migrations in sync | `uv run python manage.py makemigrations --check --dry-run` | No changes detected |
| Ruff lint | `uv run ruff check .` | All checks passed |
| Ruff format | `uv run ruff format --check .` | All files already formatted |

### TDD cycles

| Behavior | RED (before implementation) | GREEN |
|---|---|---|
| Exercise names unique ignoring case among built-ins and the user's own; allowed across users; enforced in the database | `AssertionError: True is not false` (a custom "barbell BENCH press" was saved beside the built-in) | Passed |
| Custom exercises private; built-ins read-only | 6 failures: `200 != 404` (detail GET, edit GET), `302 != 404` (edit POST, delete POST, restore POST), and `Tuples differ: ('Stolen', bob) != ('Alice Secret Row', alice)` (Bob had renamed and taken over Alice's exercise) | Passed |
| Deleting an unused custom exercise removes it permanently | `AssertionError: True is not false` (the exercise still existed) | Passed |

The referenced-exercise (archive instead of delete) branch and its tests are deferred to Phases 3 and 4, as approved by the user.

### Other checks by Claude

- Built-in data: exactly 75 built-in exercises with 75 unique names (ignoring case), none archived, covering all 10 muscle groups and all 6 equipment types (automated test).
- Headless Chrome at 360 px: library, filtered library (Chest, Z–A), custom exercise detail, form with errors, and the empty archived view had no horizontal overflow, and the screenshots matched the Option A theme.
- htmx trigger harness (vendored htmx 2.0.11 in headless Chrome, requests intercepted): two quick keystrokes produced a single debounced request with `q=squat`; changing the muscle select and the "Show archived" toggle each produced one request with all current filter values.
- The temporary account used for the visual check was deleted afterward.

## Manual Browser Verification (user)

**Performed by the user, December 3, 2026.** Phase 2 approved as complete.

| Check | Result |
|---|---|
| Search, filtering, sorting, and pagination | Pass |
| Custom exercise creation and duplicate-name validation | Pass |
| Custom exercise editing | Pass |
| Custom exercise deletion, including Cancel and confirmed delete | Pass |
| Built-in exercise detail page and the empty "Show archived" view | Pass |
| Mobile layout and appearance | Pass |
| Ownership and privacy (second account) | **Not manually verified.** Accepted by the user based on the passing automated tests (`training/tests/test_exercise_ownership.py`). |

**Issues found:** none. No corrections were needed after manual verification.

**Status:** Phase 2 complete.
