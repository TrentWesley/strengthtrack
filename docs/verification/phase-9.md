# Phase 9 Verification — Integration, Security Review, Demo Data, and Release

**Plan:** `docs/plans/strengthtrack-plan.md`, Phase 9 · **Scope:** all user stories (regression and integration), FR-9 (demo data), story 7 (limitation documented)

## Environment

- Windows 11, Python 3.14.7, Django 6.1.4, uv, Ruff (dev dependency)
- Headless Google Chrome (installed version) for the integrated browser checks and the 360/390/430 px measurements
- Automated checks run by Claude Code on December 4, 2026

## Automated Results (actual)

| Check | Command | Result |
|---|---|---|
| Test suite | `uv run python manage.py test` | **144 tests, OK** (138 from Phases 1–8, 6 new). Before the template-order change: 143 |
| System check | `uv run python manage.py check` | No issues (0 silenced) |
| Migrations in sync | `uv run python manage.py makemigrations --check --dry-run` | No changes detected (the template-order change adds `0010_template_position`) |
| Ruff lint | `uv run ruff check .` | All checks passed |
| Ruff format | `uv run ruff format --check .` | 63 files already formatted |
| Deployment check | `uv run python manage.py check --deploy` | W004, W008, W009, W012, W016, W018: expected for a local-only app (see the security review) |

### TDD cycle

| Behavior | RED (before implementation) | GREEN |
|---|---|---|
| `seed_demo` is repeatable and never touches other accounts (refuses an account that only shares the demo email, with or without `--reset`; creates a usable demo account; a plain rerun changes nothing; `--reset` refreshes only the demo account's data and deletes its videos; another user's data and video untouched) | 3 sub-test failures: `CommandError not raised`, `'demo@strengthtrack.test' not found in ''`, `unexpectedly None : the first run produced no demo account` | Passed; full suite 139 tests OK |

The `--reset` requirement was added by the user after RED was approved (a plain rerun must be non-destructive); the test was updated to match before GREEN.

### Integration tests (normal tests, `training/tests/test_integration.py`)

- `test_register_plan_train_review_edit_and_delete`: register (mixed-case email) → build a template → start → log and check sets → finish (unchecked set removed) → the next workout shows previous performance per set and a "New PR" badge → the exercise detail shows the new record → History exercise filter and name search → edit and Save Changes (rename, corrected reps) → delete the second workout, and the 215 record is gone.
- `test_the_url_list_is_fully_covered`: the app's URL names (admin excluded) must equal the test's list, so a new route can't be added without being classified.
- `test_another_users_objects_are_404_on_every_url`: for all 27 routes (28 after the template-order change added `template-move`) that take an object id, another user's object gives 404 (or 405 for the wrong method, with 404 on at least one method); routes with a session and a row id are also tried with the requester's own session id; afterwards the owner's data and video file are unchanged.
- `test_logged_out_requests_go_to_login`: every route except login and registration redirects to the login page when logged out.

## Requirements Audit

### Course requirements

| Requirement | Where it is | Tested by |
|---|---|---|
| Authentication | Email login, registration, POST logout, password change, password-confirmed account deletion, fixed 30-day sessions (`accounts/`) | `accounts/tests/*`, integration flow |
| Authorization | `LoginRequiredMiddleware`; every query scoped to `request.user`; 404 for another user's objects; built-ins read-only | Per-phase access tests; `test_integration.py` URL walk |
| One-to-many | User → templates, sessions, custom exercises; template → `TemplateExercise`; session → `SessionExercise`; session exercise → sets | Model and service tests across phases |
| Many-to-many | `WorkoutTemplate.exercises` through `TemplateExercise`; `WorkoutSession.exercises` through `SessionExercise` (used by the History exercise filter) | `test_templates.py`, `test_history.py`, integration flow |
| Validated CRUD | Exercises, templates, workouts, sets (Django forms everywhere, 422 on htmx errors, database constraints as backstops) | `test_exercise_*`, `test_template_*`, `test_set_logging.py`, `test_history_edit.py` |
| Search, sort, filter, pagination | Library (search, muscle, equipment, A–Z/Z–A, 25/page); History (name search, exercise filter, Newest/Oldest, 20/page) | `test_exercise_library.py`, `test_history.py` |
| Tested business logic | Session lifecycle, previous performance, records (Epley), provisional badges, delete-or-archive, completed-workout edit, video cleanup | `test_sessions.py`, `test_previous_performance.py`, `test_records.py`, `test_pr_badges.py`, `test_exercise_delete.py`, `test_history_edit.py`, `test_video_cleanup.py` |
| Extra feature: htmx | Autosave, check, add/remove/reorder, bottom sheets, filters, edit-mode actions, video sheet | Per-phase tests and harness runs; integrated run below |
| Extra feature: private video uploads | Upload, Range playback, replace/remove, cleanup, privacy | `test_video_*.py`; Phase 8 and Phase 9 browser runs |

### User story coverage (PRD Section 5)

"Manual" means the user's manual verification in that phase's record. Phase 9's own manual checks are at the end of this file (all passed).

| Story | Implemented in | Automated evidence | Manual verification |
|---|---|---|---|
| 1 Register | Phase 1 | `accounts/tests/test_accounts.py`, `test_email_identity.py`; integration flow | Phase 1: pass |
| 2 Log in | Phase 1 | `test_accounts.py`, `test_email_identity.py` | Phase 1: pass |
| 3 Stay logged in (30 days) | Phase 1 | `test_accounts.py` (session settings) | Phase 1: pass |
| 4 Log out (POST) | Phase 1 | `test_accounts.py` | Phase 1: pass |
| 5 Change password | Phase 1 | `test_accounts.py` | Phase 1: pass |
| 6 Delete account | Phases 1, 8 | `test_delete_account.py`; `test_video_cleanup.py` (videos) | Phase 1: pass; video cleanup automated only |
| 7 Forgot password | Phase 1 (message), Phase 9 (README) | `test_accounts.py` | Phase 1: pass (admin access) |
| 8 Built-in exercises | Phase 2 | `test_exercise_library.py` | Phase 2: pass |
| 9 Search exercises | Phase 2 | `test_exercise_library.py` | Phase 2: pass |
| 10 Filter exercises | Phase 2 | `test_exercise_library.py` | Phase 2: pass |
| 11 Sort library | Phase 2 | `test_exercise_library.py` | Phase 2: pass |
| 12 Library pagination | Phase 2 | `test_exercise_library.py` | Phase 2: pass |
| 13 Create custom exercise | Phase 2 | `test_exercise_names.py`, `test_exercise_ownership.py` | Phase 2: pass |
| 14 Edit custom exercise | Phase 2 | `test_exercise_names.py`, `test_exercise_ownership.py` | Phase 2: pass |
| 15 Delete or archive | Phase 2 | `test_exercise_delete.py` | Phase 2: pass |
| 16 View and restore archived | Phase 2 | `test_exercise_delete.py` | Phase 2: pass |
| 17 Exercise detail and records | Phases 2, 6 | `test_records.py`, `test_records_ui.py` | Phases 2 and 6: pass |
| 18 Create template | Phase 3 | `test_templates.py`, `test_template_validation.py` | Phase 3: pass |
| 19 Reorder template exercises | Phase 3 | `test_templates.py` | Phase 3: pass |
| 20 Edit and delete templates | Phase 3 | `test_templates.py`, `test_template_ownership.py` | Phase 3: pass |
| 21 Templates on the Workout tab | Phase 3; order amended in Phase 9 | `test_templates.py`, `test_template_order.py` | Phase 3: pass; user-controlled order: Phase 9 pass |
| 22 Archived exercise in a template | Phases 3, 4 | `test_templates.py`, `test_session_start.py` | Phases 3 and 4: pass |
| 23 Start from a template | Phase 4 | `test_session_start.py` | Phase 4: pass |
| 24 Start empty | Phase 4 | `test_session_start.py` | Phase 4: pass |
| 24a Rename a workout | Phases 4, 7 | `test_sessions.py`, `test_history_edit.py` | Phases 4 and 7: pass |
| 25 One active workout | Phase 4 | `test_session_start.py` | Phase 4: pass |
| 26 Autosave | Phase 4 | `test_set_logging.py` | Phase 4: pass |
| 27 Previous performance | Phase 6 | `test_previous_performance.py`; integration flow | Phase 6: pass |
| 28 Check off a set | Phase 4 | `test_set_logging.py` | Phase 4: pass |
| 29 Uncheck and correct | Phases 5, 6 | `test_set_logging.py`, `test_pr_badges.py` | Phases 5 and 6: pass |
| 30 Add and remove sets | Phase 5 | `test_session_adjustments.py`, `test_set_removal.py` | Phase 5: pass |
| 31 Add, remove, reorder exercises | Phase 5 | `test_session_add_exercise.py`, `test_session_adjustments.py` | Phase 5: pass |
| 32 PR badge | Phase 6 | `test_pr_badges.py`; integration flow | Phase 6: pass |
| 33 History and records mid-workout | Phase 6 | `test_records_ui.py` | Phase 6: pass |
| 34 Finish | Phase 4 | `test_session_finish.py` | Phase 4: pass |
| 35 Discard | Phase 4 | `test_sessions.py` | Phase 4: pass |
| 36 Browse history | Phase 7 | `test_history.py` | Phase 7: pass |
| 37 Sort and filter history | Phase 7 | `test_history.py`; integration flow | Phase 7: pass |
| 38 History pagination | Phase 7 | `test_history.py` | Automated only (Phase 7 record) |
| 39 Open a past workout | Phases 7, 8 | `test_history_access.py`, `test_video_ui.py` | Phases 7 and 8: pass |
| 40 Edit a past workout | Phase 7 | `test_history_edit.py`; integration flow | Phase 7: pass |
| 41 Delete a past workout | Phase 7 | `test_history.py`, `test_history_access.py`; integration flow | Phase 7: pass |
| 42 Attach a video | Phase 8 | `test_video_upload.py`, `test_video_ui.py` | Phase 8: pass |
| 43 Play and seek | Phase 8 | `test_video_playback.py` | Phase 8: pass (desktop browser) |
| 44 Replace or remove | Phase 8 | `test_video_cleanup.py`, `test_video_ui.py` | Phase 8: pass |
| 45 Private videos | Phase 8 | `test_video_playback.py`, `test_video_ui.py`, URL walk | Automated only so far |
| 46 Three bottom tabs | Phase 1 | `test_shell.py` | Phase 1: pass |
| 47 Fits the phone | All phases | — (layout) | Device mode in each phase; Phase 9 measurements below |

**Missing requirements found:** none. FR-9 (demo data) and the README were the open items and were added in this phase.

## Security Review (actual findings)

| Area | Finding | Action |
|---|---|---|
| Ownership | All 27 id-taking routes (28 with `template-move`) return 404 for another user's objects, including cross-session row ids and video endpoints (URL walk test). Lists are scoped to the user. | None needed; the walk test now guards new routes |
| Login required | `LoginRequiredMiddleware`; only login and registration are open (URL walk test) | None |
| CSRF | `CsrfViewMiddleware`; token sent by htmx through `hx-headers` on `<body>`; no `csrf_exempt` anywhere | None |
| Logout | `LogoutView` (POST only) | None |
| Passwords | Django's hashing and the four default password validators; account deletion and password change need the current password | None |
| Sessions | Fixed 30 days (`SESSION_COOKIE_AGE`, not extended per request); session cookie HttpOnly (Django default) | None |
| Output escaping | Template autoescaping; no `|safe` or `mark_safe`; `hx-vals` only carry fixed words or integer ids; no inline scripts with template data | None |
| Raw SQL | None (`raw()`/`extra()` not used) | None |
| Input validation | Django forms for every input, including htmx endpoints and uploads (422 with the partial) | None |
| Video access | No media URL route; files served only through the ownership-checked view with `Cache-Control: private, no-store` and `nosniff`; `SessionSet` not registered in the admin (so no file URL is shown there) | None |
| Framing and window isolation | `X-Frame-Options: DENY` and `Cross-Origin-Opener-Policy: same-origin` were both observed blocking the browser harness (it couldn't frame the app or control a pop-up of it) | None (confirmed working) |
| Transactions and files | Multi-step writes atomic; file deletions after commit (Phase 8) | None |
| `ALLOWED_HOSTS` | Defaulted to `*`, so with `runserver 0.0.0.0` any host name was accepted | **Changed:** default `localhost,127.0.0.1`; LAN access is opt-in through `DJANGO_ALLOWED_HOSTS` (README). Verified: an unlisted `Host` gets 400; with the variable set, 200 |
| `DEBUG` | On by default (local development, as approved) | Documented in the README: use LAN access only on a trusted network |
| `SECRET_KEY` | From `DJANGO_SECRET_KEY`, with a local-only default | Documented in the README |
| Sensitive files | `.gitignore` covers `db.sqlite3`, `.env*`, `private_media/`, `.claude/settings.local.json`, `.venv/` | None |
| Upload size | Over-100 MB uploads are refused by the form only after Django has received them into a temporary file | Documented as a limitation (local use) |

**Deployment check warnings (expected for local use, not fixed):** W004 (no HSTS), W008 (no HTTPS redirect), W012 and W016 (cookies not HTTPS-only) because the app runs over plain HTTP locally; W009 (the local default secret key); W018 (debug on by default).

## Interface wording correction

The video sheet said "iPhone Safari plays both MP4 and MOV", and the upload error mentioned videos "recorded on a modern phone or camera", which promised more than header validation can. Both now avoid compatibility claims: the sheet says "If the video doesn’t play, your browser may not support its format or codec (for example, some MOV files).", and the error says "This file isn’t a supported video. Please upload an MP4 or MOV file."

## Temporary Checkout Verification (uncommitted Phase 9 changes)

This is **not** a fresh GitHub clone. The local repository was cloned at commit `8708c76` (Phase 8) into a separate temporary folder, and the uncommitted Phase 9 changes (tracked diff plus the new files) were copied in. The checkout had no `db.sqlite3`, no `private_media/`, and no `.venv/`. Following the README in PowerShell:

| Step | Result |
|---|---|
| `uv sync` | Created the checkout's own `.venv` and installed Django, Ruff, and their dependencies |
| `uv run python manage.py migrate` | All migrations applied, through `training.0009_session_set_video` |
| `uv run python manage.py seed_demo` | "Demo account ready." with the email and password |
| `seed_demo` again | "The demo account already exists and was left unchanged. Run with --reset to replace its training data." |
| `uv run python manage.py runserver`, log in as the demo user | Login 302 → `/workout/`; the Workout tab showed Push, Pull, Legs; History cards "5 exercises · 15 sets · 1 h 10 min" and "Legs (short on time)" |
| Host check | An unlisted `Host: 192.168.1.20:8000` → 400; with `DJANGO_ALLOWED_HOSTS=localhost,127.0.0.1,192.168.1.20` → 200 |
| Tests and checks | 143 tests OK; `check` no issues; `makemigrations --check` no changes; Ruff clean; 62 files formatted |

uv printed a warning that the `VIRTUAL_ENV` variable from Claude's own shell (pointing at the main project's environment) didn't match and was ignored; uv used the checkout's own `.venv` as intended. This comes from the shell used for the check, not from the README steps.

**Fresh GitHub clone after pushing:** see "Fresh GitHub Clone Verification" below.

## Integrated Browser Verification (Claude, headless Chrome)

**Method.** The app sends `X-Frame-Options: DENY` and `Cross-Origin-Opener-Policy: same-origin`, so a harness can't drive it in a frame or pop-up. The harness therefore loaded each real page's markup into a harness page with the vendored htmx 2.0.11, Bootstrap 5.3.9, the app stylesheet, and the app's htmx configuration. In-page interactions used real htmx requests; full-page form submits were sent as ordinary form POSTs. It ran against the dev server with the demo account and a temporary second account. The Finish button lives in the page header, which the harness doesn't import, so the harness opened the finish dialog directly.

**Results (all passed):**
- Demo login lands on the Workout tab, which lists Push, Pull, and Legs.
- Starting Push: the previous column showed last week's sets (`200 × 8 | 200 × 7 | 200 × 6 @8.5`); typing 215 × 8 autosaved ("Saved"); checking the set showed "New PR · Heaviest, 8RM, Est. 1RM".
- A real H.264 MP4 recorded in the browser was attached to that set; it played and seeked to 1.50 s.
- The finish dialog mentioned videos; finishing led to the completed workout page with `215 × 8`.
- History: 13 workouts, the newest with "· 1 video"; the Back Squat filter showed the 4 Legs workouts and pushed `?q=&exercise=44&sort=newest`; search "short" found "Legs (short on time)".
- Edit mode: a rename was saved with Save Changes.
- Exercises: search "bench press" found 5 results; the Barbell Bench Press detail showed the new 215 record.
- Privacy: the owner got its video (206, `bytes 0-99/133487`, `private, no-store`); logout (POST) went to the login page; the temporary account then got 404 on the demo's workout page, completed workout page, edit page, video, and video sheet; its own History was empty (no cards; checked through Django's test client because the harness's own script text contains "Push").

**Widths.** Headless Chrome doesn't go narrower than 500 px, so widths were measured with fixed-width frames of page snapshots rendered for the demo account: login, Workout tab, an active workout, the template editor, History, a completed workout, edit mode, Exercises, an exercise detail, and Account, at 360, 390, and 430 px. **All 30 measurements fit their width (no horizontal scrolling)**; the tall pages measured 15 px less because of the vertical scrollbar. A 360 px screenshot of all ten screens matched the Option A layout. Seen, but existing behavior and not changed: the active workout header's "Started … · Autosave on" wraps onto two lines at 360 px, and bodyweight sets show as `0 × 10`.

**Cleanup.** The demo account was reset with `seed_demo --reset` (fresh demo data, no active workout, no videos; the harness's video file was deleted after commit) and **kept**, as the user asked. The temporary account and its 2 login sessions, and the 4 demo login sessions created by the harness, were deleted. The harness and snapshot files in `static/`, the temporary checkout, Chrome profiles, screenshots, logs, and scripts were removed; the dev server was stopped. The user's own account and data were not touched (no other account's set referenced a video, and `seed_demo` only removes files named on the demo account's own sets).

## Corrections

- **Demo test, before RED was presented:** the second-run section used the first run's workout and raised `UnboundLocalError` when the first run had produced nothing; it now asserts that first.
- **Demo test, during GREEN (mechanical):** the first-run snapshot was taken after the test itself started a Push workout, so it counted 13 workouts against the demo's 12; the snapshot is now taken before that workout starts.
- **Integration test drafts:** the template's related name (`template_items`), the History view's context key (`page`), and two Ruff findings were corrected before the tests passed.
- **README:** the records list was corrected against the code (heaviest, 1RM–12RM, estimated 1RM, most reps).
- **Harness only (not app bugs):** framing and pop-up control are blocked by the app's security headers (method changed); the headless minimum width made in-harness width checks meaningless (moved to fixed-width frames); a first snapshot attempt failed because `/workout/` correctly redirects while a workout is active, and the widths it reported came from 404 pages (discarded and re-measured); logout landing on the login page, which has no `.st-main`, stopped the first run (the remaining steps ran separately).
- **Shell:** an empty Python heredoc opened an interactive prompt that looped; it was stopped, and nothing was changed by it.

## User Redirections and Corrections After Manual Verification

Significant redirections by the user (documented in `PROMPTS.md`):

- **Many-to-many relationships (Session 3):** the research recommended plain foreign-key row models; the user required real `ManyToManyField`s through the ordered intermediary models, because the course requires many-to-many relationships.
- **PRD decisions changed during review (Session 5):** empty workouts default to "Workout" and any workout can be renamed (item 7); any individual set can be removed, with confirmation when it has work (item 10); and editing a completed workout uses an explicit Save Changes, with nothing (including videos) removed before it and Cancel deleting nothing (new item 13).
- **Plan location (Session 7):** saved to the requested `docs/plans/strengthtrack-plan.md` instead of the skill's default folder.
- **History name search (Phase 7):** added at the user's request (PRD §10 lists search for history).
- **Phase 8 clarifications:** `ftyp` structure and brand validation, streaming, concurrency handling, and documenting the filesystem/database limitation.
- **Phase 9:** `ALLOWED_HOSTS` restricted to localhost by default; `seed_demo` must not take over an account that only shares the demo email; a plain rerun must be non-destructive, with `--reset` required to replace data; no broad video compatibility claims.

Corrections made **after** the user's manual verification:

- **Phase 1:** after deleting an account, "Your account has been deleted." appeared on the Workout page after the next login instead of on the login page. Fixed with a regression test; the user accepted it on the passing test (not manually retested).
- **Phase 9:** during the final manual check, the user asked to control the template order instead of A–Z (Move up / Move down in the ⋯ menu); implemented with a focused TDD cycle (see "Change After Manual Verification").
- Phases 2–8: the user reported no issues; no corrections were needed after manual verification. (Corrections such as the Phase 7 save bar and the Phase 8 double submit were found by Claude's own checks before the manual verification.)

## Remaining Limitations and Not Verified

- **Not verified:** any physical phone (iPhone or Android), iPhone video recording or upload, and MOV playback in any browser (skipped at the user's direction).
- Documented limitations (README): local only; no password recovery by email; playback depends on the browser and codec; old MOV files without `ftyp` rejected; header-only upload validation; files and database not in one transaction (including the Windows open-file case); oversize uploads refused after they arrive.

## Fresh GitHub Clone Verification (after pushing)

Run by Claude on December 4, 2026, after commit `6a054f8` was pushed. `https://github.com/TrentWesley/strengthtrack.git` was cloned into a new temporary folder and the README's PowerShell steps were followed as written.

| Step | Result |
|---|---|
| `git clone` | Commit `6a054f8`; no `db.sqlite3`, `private_media/`, `.venv/`, or `REFLECTION.md`; `README.md` present |
| `uv sync` | Created the clone's own `.venv`; installed Django, Ruff, and their dependencies |
| `uv run python manage.py migrate` | All migrations applied, through `training.0010_template_position` |
| `uv run python manage.py seed_demo` (twice) | "Demo account ready." with the login; the second run left it unchanged and pointed to `--reset` |
| `uv run python manage.py runserver`, demo login | Login 302 → `/workout/`; templates in the order Push, Pull, Legs, with 2 Move up items; History cards "5 exercises · 15 sets · 1 h 10 min"; vendored htmx served (200) |
| Tests and checks | 144 tests OK; `check` no issues; `makemigrations --check` no changes; `ruff check` passed; `ruff format --check` 63 files formatted |

PowerShell 5.1 reported exit code 255 for the setup command because it treats uv's progress output on stderr as an error; every step's output showed success. The temporary clone was deleted afterwards.

## Manual Browser Verification (user)

**Performed by the user, December 4, 2026.** Phase 9 approved as complete.

First report: "The final manual mobile layout and cross-account privacy checks passed. Both the other account's workout URL and direct video URL returned 404." Final report: "All eight final manual verification checks passed [...] All five additional template reordering checks also passed, including persistence after refreshing and logging out and back in."

| Check | Result |
|---|---|
| 1. Demo login and template display | Pass |
| 2. Workout logging, previous performance, autosave, and PR badges | Pass |
| 3. Video upload, playback, and retention after finishing | Pass |
| 4. History search and exercise filtering | Pass |
| 5. Completed workout editing and saving | Pass |
| 6. Personal records | Pass |
| 7. Cross-account privacy: another account's workout URL and direct video URL | Pass (both 404) |
| 8. Mobile layout at 360 px | Pass |
| Template order: demo shows Push, Pull, Legs; Move up / Move down offered only where they make sense; moves reorder; order kept after refresh; kept after logging out and back in (5 checks) | Pass |
| Your own account unaffected by the demo's order / `seed_demo --reset` (optional) | Not reported separately |
| Physical phone, iPhone video, MOV playback | **Not verified** (skipped at the user's direction) |

**Issues found:** none, apart from the user-requested template-order improvement above, which was implemented and then verified by the user.

**Status:** Phase 9 complete.

## Change After Manual Verification: User-Controlled Template Order

**Requested by the user** during the manual verification: "My workout templates currently appear in alphabetical order: Legs, Pull, Push. I want to control their order. Add Move up and Move down options to the existing three-dot menu on workout templates." Requirements: the order persists across refreshes and logins, is private to each user, existing templates and workouts are preserved, the demo templates are Push, Pull, Legs, consistent with the existing exercise reordering, no drag-and-drop or new dependencies.

**What changed:**
- `WorkoutTemplate.position` (migration `0010_template_position`). The migration numbers each user's existing templates 1..n in the order the Workout tab already showed them (name A–Z, then id), so nothing moves on upgrade.
- The Workout tab lists templates by `position`; a new template goes last.
- Each card's ⋯ menu has Move up (not on the first card) and Move down (not on the last). They POST to `templates/<pk>/move/` (`training:template-move`) with `direction=up|down` (the same form and swap-and-renumber approach as moving an exercise in a workout); the page reloads with the new order. Another user's template → 404; GET → 405; an invalid direction changes nothing and shows "Choose up or down.".
- `seed_demo` creates the demo templates in the order Push, Pull, Legs.
- PRD story 21 and Section 15 (new item 14), the plan, and the README were updated.

**TDD cycle (focused):** `training/tests/test_template_order.py`, `test_each_user_orders_their_own_templates_and_the_order_is_kept`.
- **Scaffolding:** the `position` field and migration (field only), a `move_template()` that did nothing, the view, URL, and menu items.
- **Test:** templates created through the editor appear in creation order, not A–Z; Move up and Move down swap neighbours; moving past either end, an invalid direction, and a GET change nothing; the order is the same after a fresh login; the menu offers 2 Move up and 2 Move down for 3 templates; another user's template gives 404 and each user's order is independent; a new template goes last.
- **Mechanical fix before running RED:** the first assertions were put in a sub-test so later sections report too.
- **RED:** 6 sub-test failures, all on assertions (for example `Lists differ: ['Legs', 'Pull', 'Push'] != ['Push', 'Pull', 'Legs']`). The menu sub-test already passed from the scaffolding.
- **GREEN:** order by `position`; `save_template()` appends new templates; `move_template()` swaps with the neighbour and renumbers 1..n (atomic); the data migration; the demo order. The test passed.
- **Existing test updated for the changed rule:** `test_templates.py`'s "cards sorted by name" test now expects the user's order (`test_cards_in_the_users_order_with_counts_and_exercise_names`). The URL-walk test lists the new route.

**Results (actual):**
- Full suite **144 tests OK**; `check` no issues; `makemigrations --check` no changes; Ruff clean; 63 files formatted.
- **Local database:** backed up first, then migrated. Each user's template order was identical before and after `0010` (4 templates). The existing demo account was reordered to Push, Pull, Legs with the new move service; its workouts and data were not reset. The user's own template was untouched. Workouts (17) and sets (186) were unchanged by the migration.
- **360 px screenshot:** the demo's Workout tab showed Push, Pull, Legs; the middle card's ⋯ menu showed Edit template, Move up, Move down, and Delete template (red).
- **Not re-run after this change:** the temporary checkout and the integrated headless run above (they predate it); the fresh GitHub clone (after pushing).
