# Phase 6 Verification — Previous Performance and Personal Records

**Plan:** `docs/plans/strengthtrack-plan.md`, Phase 6 · **PRD stories:** 17 (complete), 27, 29 (badge recalculation), 32, 33; PRD §9.3–9.5

## Environment

- Windows 11, Python 3.14.7, Django 6.1.4, uv 0.12.7, Ruff (dev dependency)
- Headless Google Chrome (installed version) for the htmx interaction and 360 px layout checks
- Automated checks run by Claude Code on December 3–4, 2026

## Automated Results (actual)

| Check | Command | Result |
|---|---|---|
| Test suite | `uv run python manage.py test` | **106 tests, OK** (95 from Phases 1–5, 11 new) |
| System check | `uv run python manage.py check` | No issues (0 silenced) |
| Migrations in sync | `uv run python manage.py makemigrations --check --dry-run` | No changes detected (Phase 6 adds no model changes; records are never stored) |
| Ruff lint | `uv run ruff check .` | All checks passed |
| Ruff format | `uv run ruff format --check .` | 49 files already formatted |

### TDD cycles

| Behavior | RED (before implementation) | GREEN |
|---|---|---|
| Previous performance picks the latest qualifying workout per exercise and matches by set number | `AssertionError: {} != {bench: Previous(Jan 5, {1: '225 × 5 @8', 2: '232.5 × 3'}), pull-up: Previous(Jan 1, {1: '0 × 12'}), squat: Previous(Jan 3, {1: '305 × 5'})}` | Passed; full suite 96 tests OK |
| Official records follow PRD 9.4 (each type, Epley limits, weight 0 only for most reps, exact math, earliest date on ties, edits and deletions reflected) | `AssertionError: {} != {'Heaviest': Record(280, Jan 3), '1RM': …, '5RM': Record(240, Jan 2), '12RM': Record(185, Jan 1), 'Most reps': Record(20, Jan 2), 'Est. 1RM': Record(Fraction(280, 1), Jan 2)}` | Passed; full suite 97 tests OK |
| Provisional PR badges follow check order and strict improvement, and recalculate | `AssertionError: {1: [], 2: [], 3: [], 4: []} != {1: [], 2: ['Heaviest', '5RM', 'Est. 1RM'], 3: [], 4: ['Most reps']}` | Passed; full suite 98 tests OK |

### Calculation rules (as implemented)

| Rule | Where |
|---|---|
| Previous workout: the user's, finished, not the current one, with a checked set of the exercise; latest start time, ties → later-created | `previous_performance()` (subquery per exercise + one query for the sets) |
| Row *n* = that workout's checked set *n*; `225 × 5 @8`, no `@` without RPE; "—" if missing; never copied into inputs | `previous_performance()`, `set_text()`, workout template |
| Heaviest and exact-rep (1–12) records need weight > 0; most reps any weight | `set_record_values()` |
| Estimated 1RM: the weight for a single, Epley for 2–10 reps, none above 10; an exact `Fraction`, rounded to 0.1 lb only for display | `set_record_values()`, `estimate_for_display()` |
| Strict improvement only; ties keep the earliest date | `apply_set()` |
| Official records: only the user's checked sets of finished workouts; computed, never stored | `records_by_exercise()`, `official_records()` |
| Badges: official records (current workout excluded) plus the workout's checked sets in check order | `pr_badges()` |
| Privacy: every query filtered by the user; another user's custom exercise is 404 | services; `visible_exercises()` in views |

## Other checks by Claude

- **Interaction harness** (headless Chrome, the real workout markup with vendored htmx 2.0.11, Bootstrap 5.3.9, and the app stylesheet, against the dev server; history: 225 × 5 @8, 232.5 × 12 @8.5, 205 × 8):
  - The previous column showed `225 × 5 @8`, `232.5 × 12 @8.5`, `205 × 8` by set number; Back Squat showed "—" and "No previous workout"; Bench's header showed "Last Dec 1, 2026".
  - **Check order:** set 2 (230 × 5) checked first earned "New PR · 5RM, Est. 1RM"; set 1 (240 × 5) checked next earned "New PR · Heaviest, 5RM, Est. 1RM".
  - **Autosave while typing:** with "21" half-typed and focused in set 3, set 1 was autosaved to 220. The badges updated (set 1 none; set 2 "5RM, Est. 1RM"), and set 3's input was the same element, still "21", still focused.
  - **Uncheck:** unchecking set 2 recalculated the badges to none (220 × 5 beats no record).
  - **History sheet:** opened with the records (Heaviest 232.5 lb, Estimated 1RM 262.5 lb, Most reps 12, each with its date) and 1 workout; after closing, every input was unchanged.
- **360 px screenshots** (headless Chrome): the workout page with a PR badge, and the exercise detail page. No horizontal overflow; previous values wrap between words (`232.5 × 12` / `@8.5`) and are never cut off; the badge is a small green line. **Not captured:** a screenshot of the open history sheet (in two attempts it was still animating when the screenshot was taken). Its content is the same partial as the detail page, and opening and closing were verified by the harness.
- The temporary `harness@example.com` account, its data, and its own login sessions were deleted afterwards. The dev server was stopped and the harness files removed from `static/`.

## Corrections

- **Estimated 1RM rounding (before cycle 2):** `Decimal` division would make 240 × 5 slightly larger than 280 × 1 and award a false PR. Fixed by design: exact `Fraction` values, rounding for display only.
- **Cycle 2 test draft:** an unclear last assertion was replaced with a direct check that 200 × 5 gives exactly 700/3, before the test was presented.
- **Previous column wrapping:** `overflow-wrap: anywhere` could split a number mid-way; changed to `break-word`, which breaks between words and only splits a token that can't fit.
- **Shared records query:** after cycle 3, `official_records` and `pr_badges` were refactored to share `records_by_exercise()`; the TDD tests were re-run and passed.

## Manual Browser Verification (user)

**Performed by the user, December 4, 2026.** Phase 6 approved as complete.

| Check | Result |
|---|---|
| 1. Previous performance displays correctly | Pass |
| 2. New workout inputs remain empty | Pass |
| 3. PR badges appear for improved records | Pass |
| 4. Editing and unchecking sets recalculates badges | Pass |
| 5. History sheet opens and closes without losing workout data | Pass |
| 6. Exercise detail displays correct official records | Pass |
| 7. 360 px layout with no horizontal scrolling, **including the history sheet** | Pass |
| Two-account privacy | **Not manually verified.** Covered by the automated tests (`training/tests/test_records_ui.py`, `PrivacyTests`; and the other-user cases in the TDD tests), as stated by the user. |

The history sheet at 360 px, which Claude's screenshots did not capture, was checked by the user in check 7.

**Issues found:** none. No corrections were needed after manual verification.

**Status:** Phase 6 complete.
