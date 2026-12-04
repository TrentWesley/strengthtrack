# Phase 7 Verification — Workout History and Edit Mode

**Plan:** `docs/plans/strengthtrack-plan.md`, Phase 7 · **PRD stories:** 36–41, 24a (rename in edit mode); PRD §9.1 validation rules

## Environment

- Windows 11, Python 3.14.7, Django 6.1.4, uv, Ruff (dev dependency)
- Headless Google Chrome (installed version) for the htmx interaction checks and 360 px screenshots
- Automated checks run by Claude Code on December 4, 2026

## Automated Results (actual)

| Check | Command | Result |
|---|---|---|
| Test suite | `uv run python manage.py test` | **123 tests, OK** (106 from Phases 1–6, 17 new) |
| System check | `uv run python manage.py check` | No issues (0 silenced) |
| Migrations in sync | `uv run python manage.py makemigrations --check --dry-run` | No changes detected (Phase 7 adds no model changes) |
| Ruff lint | `uv run ruff check .` | All checks passed |
| Ruff format | `uv run ruff format --check .` | 52 files already formatted |

### TDD cycles

| Behavior | RED (before implementation) | GREEN |
|---|---|---|
| Save Changes applies every staged edit in one save (rename, values, added set and exercise, reorder, marked removals, unchecked set, empty exercise; renumbering; kept completion order; timestamps; records and previous performance follow) | `AssertionError: 'Push' != 'Push Day'` (the save stub wrote nothing) | Passed; full suite 107 tests OK |
| Edit mode writes nothing except a fully valid Save (read-only page, picker and unsaved actions; 17 refused saves; archived-but-existing exercise stays editable) | 13 sub-test failures: `500 != 422`, `302 != 422`, `500 != 404`, `302 != 404` | Passed; full suite 108 tests OK |
| History is private and limited to finished workouts (list, search, filter; 404 on detail, edit, picker, action, save, delete for another user's or an active workout; own delete) | 4 failures: `Couldn't find 'Alice Push'` (×3) and `True is not false` (workout not deleted) | Passed; full suite 110 tests OK |

### Validation and save rules (as implemented)

| Rule | Enforced by |
|---|---|
| Weight 0–9,999.99 (2 decimals), reps 1–100, RPE 1–10 in 0.5 steps | `EditSetForm` (extends `SetFieldForm`, same messages); weight, reps, and RPE ranges are also database check constraints. Decimal places are form-only (SQLite does not enforce them). |
| A checked set needs weight and reps | `EditSetForm.clean()` (message shared with the workout page's ✓) and the existing database check constraint |
| Name required, at most 100 characters | `WorkoutNameForm` (form-only; SQLite does not enforce `max_length`) |
| Ids belong to this workout, aren't repeated, sets stay under their own exercise row, a stored row's exercise can't change | `check_edit_rows()` → 404, before any write |
| New exercises: built-in or the user's own, not archived; no duplicates | `check_edit_rows()` → 422 ("This exercise can’t be added." / "{name} is already in this workout."); `session_exercise_unique` constraint as the backstop |
| At least one checked set must remain | `check_edit_rows()` → 422 ("No checked sets would remain. Delete the workout instead.") |
| All-or-nothing | `save_completed_workout()` is one `transaction.atomic`; all checks run before the first write |
| Kept sets updated in place; positions 1..n; stored completion order kept; new checks get `check_counter + 1…`; timestamps never written | `save_completed_workout()` |
| Records and previous performance follow edits and deletions | Computed from stored sets (Phase 6), never stored |
| History list: own finished workouts; name search (case-insensitive); Newest/Oldest with ties by id; exercise filter via the many-to-many field (subquery, so card counts stay whole-workout); 20 per page | `history_sessions()`, `HistoryFilterForm`, `Paginator` |

## Other checks by Claude

- **Interaction harness** (headless Chrome, the real History, edit, and detail markup with vendored htmx 2.0.11, Bootstrap 5.3.9, and the app stylesheet, against the dev server, as a temporary `harness@example.com` account with 24 finished workouts). All checks reported PASS:
  - **History list:** 20 cards, newest first; "Page 1 of 2"; card summary "1 exercise · 1 set · 1 h 2 min"; Oldest first via htmx with `sort=oldest` pushed to the URL; Next kept the sort (`?q=&exercise=&sort=oldest&page=2`, 4 workouts); filter Back Squat → the 7 "Legs" workouts; search "push 2" → Push 2, Push 20, Push 22.
  - **Edit mode:** ✕ on a set → struck through with Undo; **+ Add set** kept a typed 230 and the staged removal (4 sets); Undo restored the set; ✕ on Barbell Row struck its title; ↑ moved it with its removal mark and kept 230; the picker showed "Already added" twice; picking Back Squat added it with one empty set and kept the marks.
  - **Cancel:** with changes, "Discard changes?" opened, and "Keep editing" closed it; with no changes, Cancel went straight to the workout page (server log: `GET /history/35/`).
  - **Saves:** an invalid weight → 422 with the error, the typed values and removal marks kept; every set unchecked → 422 "Delete the workout instead."; a valid Save → the workout page with "Saved changes." and `230 × 5 @8`, without the removed exercise or the empty added one. The database afterwards: times unchanged, bench sets 230 × 5 @8 (order 1) and 235 × 3 (order 2), check counter unchanged at 3.
  - **Delete:** ⋯ → "Delete workout?" dialog; confirming → History with "Deleted “Delete Me”."; the bench detail page then showed a heaviest of 235 lb (the deleted 275 was gone).
- **360 px screenshots** (headless Chrome, page snapshots rendered for the same account): the History list, edit mode with a staged set removal, a refused save (error under the row, values and strike-through kept), a 12-set form scrolled down, and the workout page with the delete dialog. Every page's width was ≤ 360 px (no horizontal scrolling); the bottom tab bar measured 68 px.
- The temporary account, its data, and its own 5 login sessions were deleted afterwards; the harness and snapshot files were removed from `static/`; the Chrome profiles, screenshots, and scripts were deleted; the dev server was stopped. No other user's data was touched.

## Corrections

- **Cycle 2 test (before presenting):** the template-row fixture needed `rep_min`/`rep_max`; a wrongly accepted save cascaded into later cases, so each attempt runs in a rolled-back savepoint; crashes are returned as 500 responses so they fail an assertion.
- **Cycle 2 edge case:** the same unknown exercise id sent twice would have crashed the duplicate-name lookup; the "can be added" check now runs first.
- **Cycle 3 test (before presenting):** lambdas flagged by Ruff B023 became request tuples; list checks moved into sub-tests.
- **Normal tests:** a guessed error text and a miscounted input total were corrected to the real message and the formset totals; an assertion matching `data-changed` also matched Cancel's script, so it now checks the attribute with its value.
- **History filters at 360 px:** the sort select collapsed to just its arrow (the exercise select took the whole row). Both selects now share the row (`.st-half`).
- **Save bar didn't stick:** the interaction harness reported `position: sticky`, but the long-form screenshot showed the bar scrolling away behind the tab bar, because `.st-main`'s `overflow-x: hidden` makes it the sticky container. The bar is now `position: fixed` just above the 68 px tab bar, and the form has bottom padding; re-captured at 360 px with a scrolled 12-set form, the bar stays above the tab bar.
- **Cancel prompt:** unsaved structural changes and refused saves now also count as unsaved (`data-changed` / `data-dirty`), so Cancel asks first; covered by tests.

## Manual Browser Verification (user)

**Performed by the user, December 4, 2026.** Phase 7 approved as complete.

| Check | Result |
|---|---|
| 1. Workout history, search, sorting, and exercise filtering | Pass |
| 2. Completed workout editing, staged removals, Undo, and Cancel preserving original data | Pass |
| 3. Successful saving of completed workout changes | Pass |
| 4. Invalid value rejection and prevention of saving without checked sets | Pass |
| 5. Cancel without changes returning directly to the workout | Pass |
| 6. Workout deletion confirmation and automatic updates to personal records and previous performance | Pass |
| 7. 360 px layout: readable filters, no horizontal scrolling, and the fixed Save Changes bar | Pass |
| Pagination | **Not manually verified.** Covered by the automated tests (`training/tests/test_history.py`, `test_twenty_per_page_with_parameters_kept`) and the headless-Chrome harness, as stated by the user. |
| Two-account privacy | **Not manually verified.** Covered by the automated tests (`training/tests/test_history_access.py`; the cross-workout id cases in `test_history_edit.py`), as stated by the user. |

**Issues found:** none. No corrections were needed after manual verification.

**Status:** Phase 7 complete.
