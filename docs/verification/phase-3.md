# Phase 3 Verification — Workout Templates

**Plan:** `docs/plans/strengthtrack-plan.md`, Phase 3 · **PRD stories:** 18–21, 22 (card marking; blocking the start comes in Phase 4)

## Environment

- Windows 11, Python 3.14.7, Django 6.1.4, uv 0.12.7, Ruff (dev dependency)
- Automated checks run by Claude Code on December 3, 2026

## Automated Results (actual)

| Check | Command | Result |
|---|---|---|
| Test suite | `uv run python manage.py test` | **64 tests, OK** (44 from Phases 1–2, 20 new) |
| System check | `uv run python manage.py check` | No issues (0 silenced) |
| Migrations in sync | `uv run python manage.py makemigrations --check --dry-run` | No changes detected |
| Ruff lint | `uv run ruff check .` | All checks passed |
| Ruff format | `uv run ruff format --check .` | All files already formatted |

### TDD cycles

| Behavior | RED (before implementation) | GREEN |
|---|---|---|
| Template targets follow PRD 9.1 (form and database) | 19 failures: each of 12 invalid saves was stored (`AssertionError: True is not false`), and 7 database cases raised nothing (`IntegrityError not raised`) | Passed |
| Templates private; only visible, active exercises can be newly added | 7 failures: `200 != 404` / `302 != 404` for the edit page, picker, Save, add and remove actions, and delete of another user's template; `False is not true` (the other user's delete had removed the template) | Passed |
| A custom exercise used in a template is archived, not deleted | `Couldn't find 'used in a template, so it will be archived'` (the dialog still said delete) | Passed |

### Where each rule is enforced

| Rule | Server-side form validation | Database constraint |
|---|---|---|
| Sets 1–20 | Yes | Yes (`template_sets_1_to_20`) |
| Reps 1–100, low ≤ high | Yes | Yes (`template_reps_1_to_100_min_le_max`) |
| RPE both boxes or neither, 1–10, low ≤ high | Yes | Yes (`template_rpe_both_or_neither_1_to_10_min_le_max`) |
| RPE in 0.5 steps | Yes | No (form only) |
| At least one exercise | Yes | No (spans several rows) |
| No exercise twice in a template | Yes | Yes (`template_exercise_unique`) |
| Unique positions | Set by Save | Yes (`template_position_unique`) |
| Template name required, ≤ 100 characters | Yes | No (SQLite does not enforce the length; corrected in Session 11) |
| Own templates only; visible exercises only; archived only if already in the template | Yes (server-side scoped lookups) | No |

### Other checks by Claude

- Headless Chrome at 360 px: the Workout tab with two template cards (one with an archived exercise), the template editor, the editor with validation errors, and the empty new-template page had no horizontal overflow, and the screenshots matched the Option A theme.
- Picker harness (the real editor markup with vendored htmx 2.0.11 and Bootstrap 5.3.9, requests intercepted): opening the bottom sheet loaded the picker with the current rows; typing sent the search; picking an exercise sent `action=add:<id>` with every typed value and closed the sheet; Move down sent the whole form with `action=down:0`.
- Deleting the temporary visual-check account on the development database removed its templates, template rows, and custom exercise without a RESTRICT error.

## Manual Browser Verification (user)

**Performed by the user, December 3, 2026.** Phase 3 approved as complete.

| Check | Result |
|---|---|
| 1. Create a template: picker search and "Added" marks, single and range targets with RPE, typed values kept through ↑/↓/✕, counts and order on the card | Pass |
| 2. Validation errors (sets 0, reps 12–8, RPE 10.3, one RPE box) shown inline; Cancel leaves the template unchanged | Pass |
| 3. Edit (rename, reorder, save); delete with Cancel and with confirmation | Pass |
| 4. Archive a custom exercise used in a template (dialog says archive, card marks it); restore clears the note | Pass |
| 5. Phone / 360 px: no sideways scrolling, bottom sheet opens and closes, numeric keyboards | Pass |

**Issues found:** none. No corrections were needed after manual verification.

**Status:** Phase 3 complete.
