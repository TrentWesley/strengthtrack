# Phase 5 Verification — Adjusting a Workout in Progress (Edit Layout Mode)

**Plan:** `docs/plans/strengthtrack-plan.md`, Phase 5 · **PRD stories:** 29 (edit and uncheck), 30, 31; PRD §9.2 (removing a set, renumbering)

## Environment

- Windows 11, Python 3.14.7, Django 6.1.4, uv 0.12.7, Ruff (dev dependency)
- Headless Google Chrome (installed version) for the htmx interaction and 360 px layout checks
- Automated checks run by Claude Code on December 3, 2026

## Automated Results (actual)

| Check | Command | Result |
|---|---|---|
| Test suite | `uv run python manage.py test` | **95 tests, OK** (82 from Phases 1–4, 13 new) |
| System check | `uv run python manage.py check` | No issues (0 silenced) |
| Migrations in sync | `uv run python manage.py makemigrations --check --dry-run` | No changes detected (Phase 5 adds no model changes) |
| Ruff lint | `uv run ruff check .` | All checks passed |
| Ruff format | `uv run ruff format --check .` | 45 files already formatted |

### TDD cycles

| Behavior | RED (before implementation) | GREEN |
|---|---|---|
| Removing a set: empty → at once; recorded work (weight 0 included) or checked → confirmation; last set kept; renumbered 1..n with values and check order kept | `AssertionError: Lists differ` at line 64: after removing an empty set, the next set kept position 3 instead of 2 (no renumbering) | Passed; full suite 83 tests OK |
| Adding an exercise: built-in or own active custom only, one empty set at the end; duplicate refused by name; archived, other users', and unknown ids refused | `Couldn't find 'Barbell Bench Press is already in this workout.'` at line 82 (only a generic refusal). The first run raised `IntegrityError` instead; the scaffolding was fixed to turn it into a generic refusal before approval | Passed; full suite 84 tests OK |
| Every Phase 5 endpoint is 404 for another user's workout, mixed ids, and a finished workout, changing nothing | 6 failures, `200 != 404`: Add set, move, and remove exercise on another user's active workout and on the user's own finished workout | Passed; full suite 85 tests OK |

### Where each rule is enforced

| Rule | Server-side (form or service) | Database constraint |
|---|---|---|
| Only built-in or own active custom exercises can be added | Yes (`AddExerciseForm` limited to `picker_exercises`) | No |
| No exercise twice in a workout | Yes (named message) | Yes (`session_exercise_unique`, backstop) |
| Set removal needs confirmation for recorded work | Yes (`remove_set`) | No |
| An exercise keeps at least one set | Yes (`remove_set`) | No |
| Removing an exercise needs confirmation | Yes (`remove_exercise`) | No |
| Move direction is up or down | Yes (`MoveExerciseForm`) | No |
| Positions renumbered 1..n after removal or move | Yes (atomic services) | No |
| Own active workout only, ids must belong to the workout in the URL | Yes (scoped lookups → 404) | No |

## Other checks by Claude

- **Interaction harness** (headless Chrome, the real workout markup with vendored htmx 2.0.11 and Bootstrap 5.3.9, against the dev server):
  - Edit layout turned on from the ⋯ menu.
  - **Type, then ✕ at once:** weight 0 typed into an empty set, then its ✕ tapped immediately. The autosave ran first (`POST sets/14/ 200`), then the removal (`200`), which returned the "Remove set?" dialog, and the dialog opened. **Cancel** sent nothing, and the set kept its 0.
  - **✕ again, then Remove:** the set was removed, and the remaining Bench sets renumbered 1, 2.
  - **Empty set ✕:** removed at once with no dialog, and the remaining sole set's ✕ was disabled.
  - **Type weight and reps, tap ✓, then ↑ at once:** four requests in order (save, save, check, move). The moved card showed 225 ✓.
  - **Picker:** opened with two "Already added" rows. Picking Deadlift added its card and closed the sheet.
  - **Add set, then type and ✓ at once:** the new set saved and was checked (315 ✓).
  - Reloading the page showed the same data the screen showed.
  - The harness loaded Bootstrap's CSS but not the app's stylesheet, so its "is visible" readings are not meaningful; visibility was checked with the screenshots below instead.
  - The harness ran before "+ Add set" was restyled; that change only replaced the button's class and CSS.
- **360 px screenshots** (headless Chrome, the real page after a server restart): normal mode (no ✕ or ↑ ↓; video buttons shown), Edit layout (Done bar; ↑ ↓ ✕ on each card, first ↑ and last ↓ disabled; red ✕ in place of the video button, faded on a sole set), and the picker sheet. No horizontal overflow in any of them.
- The temporary `harness@example.com` account, its data, and only its own login sessions were deleted afterwards. The dev server was stopped, and the harness files were removed from `static/`.

## Corrections

- **"+ Add set" looked heavy:** the full-width outlined button on every card cluttered the logging screen, so it is now a quiet text button.
- **Move direction was read without a form:** the move endpoint now validates `direction` with `MoveExerciseForm` (422 for anything but up or down), as CLAUDE.md requires.
- **Stale screenshot:** the first screenshot after the restyle was served by a dev server started with `--noreload`, which kept the cached template. The server was restarted and the screenshot retaken.

## Manual Browser Verification (user)

**Performed by the user, December 3, 2026.** Phase 5 approved as complete.

| Check | Result |
|---|---|
| Normal workout screen stays clean and uncluttered | Pass |
| Adding sets | Pass |
| Removing sets: Cancel leaves data unchanged, weight 0 asks for confirmation, renumbering, last set kept | Pass |
| Reordering and removing exercises with recorded values kept; leaving Edit layout | Pass |
| Searching and adding exercises through the picker | Pass |
| Building an empty workout from scratch and finishing it | Pass |
| Original workout templates unchanged | Pass |
| Mobile layout at 360 px without horizontal scrolling | Pass |
| Two-account privacy | **Not manually verified.** Verified by the automated tests (`training/tests/test_session_adjust_access.py`), as stated by the user. |
| Archived exercises can't be added | **Not manually verified.** Verified by the automated tests (`training/tests/test_session_add_exercise.py`, `test_session_adjustments.py`), as stated by the user. |

**Issues found:** none. No corrections were needed after manual verification.

**Status:** Phase 5 complete.
