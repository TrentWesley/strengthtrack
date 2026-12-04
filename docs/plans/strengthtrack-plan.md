# Plan: StrengthTrack

> **Source PRD:** `docs/plans/strengthtrack-prd.md` (approved). Also follows `CLAUDE.md`, `docs/plans/strengthtrack-design-decisions.md`, `docs/research/strengthtrack-research.md`, and the approved Option A prototype (`docs/prototypes/`, variant A).
>
> **Status:** Approved by the user on December 3, 2026 (all nine phases, unchanged) · **Submission deadline:** December 10, 2026

Each phase is a thin vertical slice (model → migration → service → form/view → template → tests) that works and can be verified on its own. Complete phases **one at a time**, in order, following the phase workflow in `CLAUDE.md`.

---

## Architectural Decisions

These apply across all phases.

- **Apps:**
  - `config`: project settings and root URLs.
  - `accounts`: User, registration, password change, account deletion.
  - `training`: everything else.
  - Business rules live in `training`'s services module (per `CLAUDE.md`).
- **Models** (PRD Section 8):
  - `accounts.User`: custom, email login.
  - `training.Exercise`.
  - `training.WorkoutTemplate`, with many-to-many `exercises` through `TemplateExercise`.
  - `training.WorkoutSession`, with many-to-many `exercises` through `SessionExercise`.
  - `training.SessionSet`.
  - Each model is introduced in the first phase that needs it. Migrations stay additive.
- **Identifiers:** integer primary keys in URLs. No slugs.
- **URLs** (namespaced `accounts:` and `training:`):
  - `/` redirects to `/workout/`.
  - Accounts: `/accounts/login/`, `/accounts/logout/` (POST), `/accounts/register/`, `/accounts/` (account page), `/accounts/password/`, `/accounts/delete/`.
  - Workout tab: `/workout/`. It shows the active session when one exists, otherwise templates.
  - Templates: `/templates/new/`, `/templates/<id>/edit/`, `/templates/<id>/delete/`.
  - Sessions:
    - `/sessions/start/<template id>/` and `/sessions/start-empty/` (POST);
    - `/sessions/<id>/` (active logging);
    - `/sessions/<id>/finish/` and `/sessions/<id>/discard/` (POST).
  - Set and exercise actions: small POST endpoints under `/sessions/<id>/…` for autosave, check, add/remove set, move/remove/add exercise, and rename.
  - History: `/history/`, `/history/<id>/`, `/history/<id>/edit/`, `/history/<id>/delete/`.
  - Exercises:
    - `/exercises/`, `/exercises/new/`, `/exercises/<id>/`, `/exercises/<id>/edit/`;
    - `/exercises/<id>/delete/` and `/exercises/<id>/restore/` (POST);
    - `/exercises/<id>/sheet/` (history and records bottom sheet).
  - Videos: `/videos/<set id>/` (ownership-checked playback with Range support), plus upload and remove endpoints per set.
- **Authorization:**
  - `LoginRequiredMiddleware`, exempting only login and registration.
  - Every lookup is scoped to `request.user`. Other users' objects return 404.
  - CSRF through `hx-headers` on `<body>`.
- **Frontend:**
  - Django templates and template partials.
  - Vendored htmx 2.0.11 and Bootstrap 5.3.9.
  - One project CSS file implementing the Option A dark theme.
  - Bottom sheets use Bootstrap offcanvas.
  - htmx validation errors return 422 (htmx is configured to swap them).
- **Media:** videos are stored under `private_media/`, which is git-ignored and never routed.
- **Settings:** `America/Chicago` with `USE_TZ`, a fixed 30-day `SESSION_COOKIE_AGE`, and secrets and debug settings from environment variables with local defaults.

### Standard Definition of Done (every phase)

- [ ] The phase's acceptance criteria are met.
- [ ] `uv run python manage.py test` passes, including the new tests.
- [ ] `uv run ruff check .` and `uv run ruff format --check .` pass with no warnings.
- [ ] Manual browser verification is performed and **confirmed by the user**, with actual results recorded in `docs/verification/phase-<N>.md`.
- [ ] Significant corrections are documented in the verification file and `PROMPTS.md`.
- [ ] `PROMPTS.md` has a session entry for the phase.
- [ ] Committed and pushed. The working tree is clean.

### Schedule (target)

| Date | Phases |
|---|---|
| Thu Dec 3 – Fri Dec 4 | 1, 2 |
| Sat Dec 5 | 3, 4 |
| Sun Dec 6 | 5, 6 |
| Mon Dec 7 | 7 |
| Tue Dec 8 | 8 |
| Wed Dec 9 | 9 |
| Thu Dec 10 | Buffer, final checks, user's `REFLECTION.md`, submission |

**Highest-risk phases:** 4 (core logging and htmx), 7 (edit mode with Save Changes), and 8 (video Range serving on iPhone). If a phase slips, tell the user early. Do not cut approved scope without their approval.

### Story Coverage

| PRD stories | Phase |
|---|---|
| 1–7, 46, 47 | 1 (46–47 are re-verified in every UI phase) |
| 8–16, 17 (shell) | 2 |
| 18–22 | 3 (22's start-block is in phase 4) |
| 22, 23, 24, 24a, 25, 26, 28, 34, 35 | 4 |
| 29 (edit/uncheck), 30, 31 | 5 |
| 17 (complete), 27, 29 (badge recalculation), 32, 33 | 6 |
| 36–41, 24a (rename in edit mode) | 7 |
| 42–45, 6 (video cleanup) | 8 |
| All (integration); 7 (limitation documented) | 9 |

---

## Phase 1: Project Foundation and Accounts

> **Status: Complete** (approved by the user on December 3, 2026). Verification: `docs/verification/phase-1.md`.

**User stories:** 1, 2, 3, 4, 5, 6, 7, 46 (shell), 47

### Objectives

A running Django project with email-based private accounts and the Option A dark-theme shell (header, three bottom tabs, empty tab pages), so that every later phase plugs into a working, secured layout.

### Implementation Tasks

- Create the Django project (`config`) and the `accounts` and `training` apps with uv.
- **Before the first migration:**
  - Create the custom `User` with email as the login field, stored lowercase, no username.
  - Write its manager (lowercasing, case-insensitive lookup by natural key).
  - Set `AUTH_USER_MODEL`.
  - Then run the first `makemigrations` and `migrate`.
- Add `private_media/` to `.gitignore`.
- Settings:
  - time zone `America/Chicago` with `USE_TZ`;
  - 30-day `SESSION_COOKIE_AGE`, with expire-at-browser-close off;
  - the four default password validators;
  - `LoginRequiredMiddleware`;
  - secret key and debug from environment variables;
  - a `MEDIA_ROOT` pointing to `private_media/` with no media URL route;
  - static files configuration.
- Vendor htmx 2.0.11 and Bootstrap 5.3.9 (CSS and the JS bundle, with license files) under `static/vendor/`. Verify the SHA-384 values against the research doc.
- Base template:
  - viewport meta tag, the dark theme CSS, and the CSRF `hx-headers` on `<body>`;
  - the htmx config so 422 responses swap;
  - a header with an account icon, three bottom tabs with icons and labels, and a toast/feedback area.
- Pages:
  - registration, login (with the "ask the administrator" note), and an account page with POST logout;
  - password change, and account deletion with a password confirmation (deletes the user);
  - placeholder Workout, History, and Exercises pages.
- Admin: a `UserAdmin` subclass using email, so the administrator can reset passwords.

### Automated Tests (TDD: write first)

- Registration:
  - creates a user with a lowercased email;
  - rejects a duplicate email in different case;
  - enforces the password validators;
  - logs the user in.
- Login works with a mixed-case email. Bad credentials show a generic error.
- Logout rejects GET and logs out on POST.
- Every app page redirects anonymous users to login; login and registration are reachable.
- Password change requires the current password, and the user stays logged in.
- Account deletion:
  - a wrong password is rejected and the user remains;
  - the correct password deletes the user and logs them out.
- `SESSION_COOKIE_AGE` is 30 days.

### Manual Browser Verification

- [ ] Register, log out, and log in with different email capitalization.
- [ ] A wrong password shows a generic error. Mismatched or short passwords on registration show inline errors.
- [ ] Change the password, then log in with the new one.
- [ ] Delete an account with a wrong password (refused), then the right one (deleted, returned to login).
- [ ] Dark theme matches the prototype shell. Three bottom tabs work, and the account icon works.
- [ ] Device mode at 360, 390, and 430 px: no horizontal scrolling.
- [ ] `git status` doesn't show `private_media/` or `db.sqlite3`.

### Acceptance Criteria

- [ ] Stories 1–7 pass their PRD acceptance criteria.
- [ ] The custom user model is in the first migration. No migration references `auth.User`.
- [ ] All pages except login and registration require login.
- [ ] Vendored assets load with no network access, and the hashes are verified.

### Definition of Done

Standard DoD.

---

## Phase 2: Exercise Library and Custom Exercises

> **Status: Complete** (approved by the user on December 3, 2026). Verification: `docs/verification/phase-2.md`.

**User stories:** 8, 9, 10, 11, 12, 13, 14, 15, 16, 17 (detail page with records shown as "—" until Phase 6)

### Objectives

A searchable, filterable, sortable, paginated exercise library with about 75 built-in exercises and private custom exercises (create, edit, delete-or-archive, restore). This is the first validated CRUD slice.

### Implementation Tasks

- `Exercise` model:
  - optional owner (empty owner = built-in), name, muscle group and equipment choices (PRD 8.5), optional description, archived flag;
  - two case-insensitive unique constraints: per owner, and among built-ins.
- A data migration with about 75 built-in exercises across all muscle groups and equipment types. Review the list with the user in this phase.
- Library page:
  - live search by name (htmx, short delay), muscle and equipment filters, sort A–Z or Z–A, 25 per page, and a "Show archived" toggle;
  - all parameters in the URL and kept across pages;
  - the htmx partial re-renders the list and pagination and pushes the URL.
- Custom exercise create and edit form. A clean-name check rejects clashes with built-in exercises and the user's own exercises, ignoring case.
- Exercise detail page with name, meta, description, a records section (shows "—" for now), and a "Last 5 workouts" section (empty state for now).
- Delete-or-archive service:
  - permanent delete when unreferenced, archive otherwise;
  - only "unreferenced" is reachable in this phase. Phases 3 and 4 add the template and session references and their tests.
- Restore action.
- Built-in exercises show no edit or delete controls. Every lookup is scoped to "built-in or mine".

### Automated Tests (TDD for rules and security)

- About 75 built-in exercises exist after migrations, with no owner.
- Case-insensitive uniqueness: a custom name versus a built-in, a custom name versus the user's own, and the same name allowed for two different users.
- Search, each filter, the combination, both sort orders, page size 25, and parameters kept across pages.
- Archived exercises are excluded by default and listed with the toggle. Restore works.
- An unreferenced custom exercise is permanently deleted.
- **Security:**
  - another user's custom exercise returns 404 for detail, edit, delete, and restore;
  - built-in edit and delete URLs return 404 or are refused;
  - users never see others' custom exercises in lists.

### Manual Browser Verification

- [ ] Type in search: results update without reloading the page, and the URL updates.
- [ ] Combine the filters and sort, page through, reload: the state persists.
- [ ] Create a custom exercise and try a duplicate name in different case (inline error). Edit it. Delete it.
- [ ] Toggle "Show archived" (empty for now, which is expected).
- [ ] Second account: the first user's custom exercise is not visible, and its URL returns 404.
- [ ] Cards and spacing match the Option A prototype at 360 px with no horizontal scrolling.

### Acceptance Criteria

- [ ] Stories 8–16 pass. Story 17 passes except for the record values and session lists, which are completed in Phase 6.
- [ ] Search, sorting, filtering, and pagination are working and tested.

### Definition of Done

Standard DoD. The built-in exercise list is reviewed by the user.

---

## Phase 3: Workout Templates (many-to-many through TemplateExercise)

> **Status: Complete** (approved by the user on December 3, 2026). Verification: `docs/verification/phase-3.md`.

**User stories:** 18, 19, 20, 21, 22 (marking archived exercises; blocking the start comes in Phase 4)

### Objectives

Users build and manage reusable templates on the Workout tab. This slice delivers the first **many-to-many relationship with an intermediary model**.

### Implementation Tasks

- `WorkoutTemplate` model (user, name), with a many-to-many `exercises` through `TemplateExercise`.
- `TemplateExercise`:
  - fields: position, set count, rep min/max, optional RPE min/max;
  - constraints: unique (template, exercise); rep min ≤ max; RPE both-or-neither with min ≤ max;
  - its exercise foreign key uses **RESTRICT**.
- Template editor:
  - name;
  - an exercise list with sets, reps (min–max), and RPE (min–max) inputs;
  - up/down reorder and remove (htmx);
  - an "Add exercise" bottom-sheet picker with live search that excludes archived exercises and marks already-added ones.
  - Validation follows PRD 9.1 (sets 1–20, reps 1–100, RPE 1–10 in 0.5 steps, min ≤ max). A single target means the same value in both boxes.
- Workout tab (no active session yet):
  - template cards with the name, exercise and set counts, and exercise names, sorted by name (changed in Phase 9 at the user's request: the user's own order, see Phase 9);
  - a ⋯ menu with Edit and Delete (with confirmation);
  - a "+ New template" button;
  - Start buttons are present but wired in Phase 4.
- Archived exercises in a template are shown struck through with a "remove or replace" note.
- Extend delete-or-archive: an exercise referenced by a template is archived, not deleted.

### Automated Tests (TDD for rules and security)

- Template validation: set bounds, rep bounds, min ≤ max, RPE pairing, step, and range.
- Duplicate exercise in a template is rejected (form and database constraint).
- Reordering swaps positions. Removing renumbers positions.
- Relationship: `template.exercises` returns the exercises through `TemplateExercise`, and the exercise's reverse relation lists its templates.
- Deleting a template deletes its template exercises and nothing else.
- A custom exercise used in a template is **archived** on delete.
- **Security:**
  - another user's template returns 404 for edit, delete, and all htmx endpoints;
  - the picker never offers other users' custom exercises or archived ones.

### Manual Browser Verification

- [ ] Create "Push Day" with 5 exercises, single and range targets, and optional RPE. Reorder. Remove one. Save.
- [ ] Invalid inputs (reps 12–8, sets 0, RPE 10.3, a single RPE box filled) show inline errors.
- [ ] The picker search works, and "already added" items can't be picked.
- [ ] Edit and delete a template, with confirmation.
- [ ] Archive a custom exercise used in a template: the template card marks it.
- [ ] Layout matches the prototype at 360 px with no horizontal scrolling.

### Acceptance Criteria

- [ ] Stories 18–21 pass. Story 22's card marking passes.
- [ ] The many-to-many relationship through `TemplateExercise` works and is tested.

### Definition of Done

Standard DoD.

---

## Phase 4: Start, Log, Finish, and Discard a Workout

> **Status: Complete** (approved by the user on December 3, 2026). Verification: `docs/verification/phase-4.md`.

**User stories:** 22 (start blocked), 23, 24, 24a (active rename), 25, 26, 28, 34, 35

### Objectives

The core tracer bullet: start a workout from a template or empty, log sets with autosave, check sets, rename, resume after closing, and finish or discard. This slice delivers the second **many-to-many relationship** (sessions to exercises).

### Implementation Tasks

- `WorkoutSession` model:
  - user, name, started at, finished at (empty = active), check counter;
  - many-to-many `exercises` through `SessionExercise`;
  - a partial unique constraint for one active session per user.
- `SessionExercise`:
  - position and copied targets (optional);
  - unique (session, exercise);
  - exercise foreign key uses **RESTRICT**.
- `SessionSet`:
  - position, optional weight, reps, and RPE, completed flag, completed order;
  - check constraints from PRD 8.4.
- Start service (in a transaction):
  - blocked if a session is active, or if the template contains an archived exercise (message names the exercise);
  - copies the template's exercises, order, and targets;
  - creates the planned empty sets.
- Start an empty workout, named "Workout".
- Workout tab: when a session is active, open it directly. Template Start buttons are disabled while it's active, and a Resume Workout card appears where relevant.
- Logging page (Option A cards):
  - header with a tappable name to rename (autosaved), the start time, and a "Saved" indicator;
  - a Finish button and a ⋯ menu (Discard);
  - set rows: number, previous column (shows "—" until Phase 6), weight, reps, RPE, a video button placeholder (disabled until Phase 8), and the ✓ button;
  - `inputmode` attributes and 16 px inputs.
- Autosave each field (htmx, on change):
  - validated with the PRD 9.1 rules;
  - invalid values return 422 with an inline error and keep the last valid value;
  - the input is not replaced, so focus is kept.
- Check and uncheck:
  - checking requires valid weight and reps;
  - the set gets the next completed order;
  - the row turns green and re-renders through htmx.
- Finish (in a transaction):
  - requires at least one checked set;
  - the confirmation warns that unchecked sets will be discarded;
  - deletes unchecked sets and empty exercises, sets finished at, and redirects to a simple completed-workout page (the full detail page comes in Phase 7).
- Discard: confirmation, then delete.
- Extend delete-or-archive: an exercise referenced by any session (active or finished) is archived.

### Automated Tests (TDD for rules and security)

- Start:
  - copies exercises, order, and targets;
  - creates the right number of empty sets;
  - later template edits don't change the session;
  - blocked when a session is active (service and database constraint);
  - blocked when the template has an archived exercise.
- Empty start is named "Workout". Renaming validates (required, up to 100 characters) and saves.
- Autosave:
  - valid values are saved;
  - invalid weight, reps, or RPE returns 422 and keeps the stored value;
  - editing a checked set can never make it invalid.
- Check:
  - refused without valid weight and reps;
  - assigns increasing completed order;
  - uncheck clears it.
- Finish:
  - refused with no checked sets;
  - deletes unchecked sets and empty exercises;
  - sets finished at;
  - allows starting a new session afterward.
- Discard deletes the session and its sets.
- Relationship: `session.exercises` works through `SessionExercise`.
- An exercise used in a session is archived on delete.
- **Security:** another user's session returns 404 for every endpoint, including the start endpoint with another user's template.

### Manual Browser Verification

- [ ] Start Push Day: cards and empty set rows appear with targets.
- [ ] Type values: "Saved" appears. Enter "abc" or "-5": an inline error appears and the value is not stored (check by reloading).
- [ ] Check a set without reps (refused), then with values (turns green). Uncheck it.
- [ ] Rename the workout. Close the tab, reopen `/workout/`: the session resumes with all values.
- [ ] Template Start buttons are disabled while a session is active.
- [ ] Finish with no checked sets (refused). Finish with some: unchecked sets are gone afterward.
- [ ] Start an empty workout and discard it, with confirmation.
- [ ] A template with an archived exercise can't be started, and the message names the exercise.
- [ ] Real phone on the LAN: numeric keyboards, no zoom on focus, rows fit at the phone's width.

### Acceptance Criteria

- [ ] Stories 22–26, 28, 34, 35, and the active-session part of 24a pass.
- [ ] The many-to-many relationship through `SessionExercise` works and is tested.
- [ ] Autosave survives closing and reopening the app.

### Definition of Done

Standard DoD.

---

## Phase 5: Adjusting a Workout in Progress (Edit Layout Mode)

> **Status: Complete** (approved by the user on December 3, 2026). Verification: `docs/verification/phase-5.md`.

**User stories:** 29 (edit and uncheck), 30, 31

### Objectives

Users adapt a live workout: add sets, remove any individual set, and add, remove, or reorder exercises, all through Edit layout mode, without touching the template.

### Implementation Tasks

- "Add set" on each exercise card appends an empty row.
- "Edit layout" mode, toggled from the workout ⋯ menu:
  - each exercise card shows up, down, and remove;
  - each set row shows a ✕ in place of the video button.
- Remove an individual set:
  - confirmation if the set is checked, has values, or has a video;
  - an empty unchecked set is removed immediately;
  - sets are renumbered 1..n;
  - an exercise keeps at least one set.
- Add an exercise through the bottom-sheet picker with live search. Excludes archived exercises; already-added ones are marked and can't be picked.
- Remove an exercise (confirmation). Reorder exercises with up and down.
- All of these are htmx partial updates. The template is never changed.

### Automated Tests (TDD for rules and security)

- Removing a middle set renumbers the remaining sets. The last remaining set can't be removed.
- The confirmation requirement is computed correctly: checked, has values, or has a video versus empty.
- Adding a duplicate exercise is refused. Archived exercises can't be added.
- Reorder swaps positions. Removing an exercise deletes its sets.
- The template is unchanged after any of these.
- **Security:** another user's session, set, or session exercise returns 404 on every endpoint.

### Manual Browser Verification

- [ ] Add a set. Enter Edit layout and remove the middle set of three: the rest renumber, and a set with values asks for confirmation first.
- [ ] Add an exercise through the picker: search, "already added", and the new card appears.
- [ ] Reorder and remove exercises. Leave Edit layout: rows are uncluttered again.
- [ ] Open the template afterward: unchanged.
- [ ] 360 px: Edit layout controls fit with no horizontal scrolling.

### Acceptance Criteria

- [ ] Stories 30 and 31 pass. The edit and uncheck part of story 29 passes.

### Definition of Done

Standard DoD.

---

## Phase 6: Previous Performance and Personal Records

> **Status: Complete** (approved by the user on December 4, 2026). Verification: `docs/verification/phase-6.md`.

**User stories:** 17 (complete), 27, 29 (badge recalculation), 32, 33

### Objectives

The progressive-overload features: last time's matching set beside every row, the previous session date, personal records with dates, the in-workout history bottom sheet, and provisional PR badges in check order.

### Implementation Tasks

- Services:
  - **previous performance:** the most recent finished session (by start time, excluding the current one) with at least one checked set of the exercise; completed sets keyed by position; the last 5 qualifying sessions;
  - **official records:** heaviest weight, best weight for each rep count 1–12, most reps, and estimated 1RM, each with the date it was set. Computed in Python with `Decimal`, following the PRD 9.4 rules;
  - **provisional badges:** official records plus the session's checked sets in completed order, counting strict improvements only, with the first qualifying set establishing a record.
- The workout page shows the previous column (`225 × 5 @8`, with the `@` part omitted when there's no RPE, "—" otherwise) and the header date or "No previous workout".
- Loading uses a fixed number of queries (a subquery for the latest qualifying session per exercise, plus one query for its sets).
- Show "New PR · <types>" under rows. Check, uncheck, and edit responses re-render the exercise card's rows, so badges recalculate.
- History bottom sheet (Bootstrap offcanvas, loaded through htmx): records plus the last 5 sessions. The workout state stays in place.
- Complete the exercise detail page: records with dates, estimated 1RM labeled "Estimated" and shown to 0.1 lb, and the last 5 workouts.

### Automated Tests (TDD: core business logic)

- **Previous performance:**
  - picks the most recent qualifying session;
  - ignores unchecked sets, unfinished sessions, the current session, and sessions with no checked set of the exercise;
  - works across templates;
  - matches by position;
  - returns nothing for missing positions;
  - other users' data is never included.
- **Records:**
  - each record type;
  - Epley for 2–10 reps, the actual weight for singles, no estimate above 10;
  - zero-weight sets count only for most reps;
  - RPE is ignored;
  - exact decimal results;
  - recalculated after a set is edited or a session is deleted.
- **Badges:**
  - check order matters (240 × 5 checked before 235 × 5: only 240 earns the badge);
  - ties never earn a badge;
  - the first qualifying set establishes a record;
  - unchecking or editing a set recalculates;
  - records become official only after finish.
- **Query count:** the workout page uses the same number of queries with 2 exercises as with 6.
- **Security:** the bottom sheet and detail page return 404 for another user's custom exercise, and never use another user's sessions.

### Manual Browser Verification

- [ ] Finish a Push Day. Start another: the previous values appear per set, with the date in the header, and "—" where there is no match.
- [ ] Beat the 5-rep best: the badge appears on check. Uncheck it: the badge disappears. Check a lower set first, then a higher one: the badges follow check order.
- [ ] Open the history sheet mid-workout, then close it: the inputs are unchanged.
- [ ] Exercise detail: records with dates, "Estimated" 1RM, and the last 5 workouts.
- [ ] 360 px: the previous column is readable with no horizontal scrolling.

### Acceptance Criteria

- [ ] Stories 17, 27, 32, and 33 pass. The badge part of story 29 passes.
- [ ] Business logic beyond CRUD is fully covered by tests.

### Definition of Done

Standard DoD.

---

## Phase 7: Workout History and Edit Mode (Save Changes / Cancel)

> **Status: Complete** (approved by the user on December 4, 2026). Verification: `docs/verification/phase-7.md`.

**User stories:** 36, 37, 38, 39, 40, 41, 24a (rename in edit mode)

### Objectives

Browse, filter, sort, and page through completed workouts. View details. Delete a workout. Edit a past workout with an explicit **Save Changes**, where **Cancel deletes nothing**.

### Implementation Tasks

- History list:
  - the user's finished sessions as cards with name, date, exercise count, completed set count, and duration (the video count is added in Phase 8);
  - sort Newest or Oldest;
  - filter by exercise, using the session–exercise many-to-many relationship;
  - 20 per page, with parameters in the URL and kept across pages;
  - htmx list swap with the URL pushed.
- Detail page: date, time range, and exercises with completed sets.
- Delete a workout (confirmation). Records and previous performance recalculate automatically.
- Edit mode (no autosave):
  - **Form:** a form or formset of all sets plus the workout name. Supports value edits, check and uncheck, added set rows, added exercises (picker), reorder, and marking sets or exercises for removal (shown struck through, with Undo).
  - **Bar:** a sticky Cancel / Save Changes bar.
  - **Save Changes:** validates everything with the PRD 9.1 rules and applies it in one transaction, deleting marked sets and exercises, unchecked sets, and exercises left empty. Blocked if no checked sets would remain.
  - **Cancel:** confirms if there are unsaved changes, then discards them. Stored data is untouched.

### Automated Tests (TDD for rules and security)

- Only finished sessions belonging to the user are listed.
- Sort orders, the exercise filter, 20 per page, and parameters kept across pages.
- Delete removes the session. Records and previous performance change accordingly.
- **Edit mode:**
  - the edit page itself writes nothing;
  - Cancel deletes and changes nothing;
  - Save Changes applies edits, renames, deletions, and reorders in one transaction;
  - invalid values block the whole save with errors and nothing changes;
  - Save Changes is blocked when no checked sets would remain;
  - positions are renumbered.
- **Security:** another user's workout returns 404 for detail, edit, save, and delete. Unfinished sessions don't appear in history.

### Manual Browser Verification

- [ ] History shows the finished workouts. Sort, filter by Bench Press, page, reload: the state persists.
- [ ] Open a workout and edit it:
  - change values, rename, add a set, and mark a set and an exercise for removal (struck through, Undo works);
  - **Cancel** → nothing changed;
  - repeat, then **Save Changes** → the changes are applied.
- [ ] Try to save with every set unchecked: blocked with a message.
- [ ] Delete a workout (confirm). The exercise records update.
- [ ] 360 px layout, including the sticky bar. No horizontal scrolling.

### Acceptance Criteria

- [ ] Stories 36–41 and the edit-mode part of story 24a pass.
- [ ] Cancel never deletes data. Save Changes is the only path that removes data in edit mode.

### Definition of Done

Standard DoD.

---

## Phase 8: Private Lift Videos

> **Status: Complete** (approved by the user on December 4, 2026). Verification: `docs/verification/phase-8.md`.

**User stories:** 42, 43, 44, 45, 6 (video cleanup on account deletion)

### Objectives

Attach one private MP4 or MOV video to a set, play and seek it on an iPhone, and replace or remove it. Files are cleaned up on every kind of deletion, but **never on Cancel**.

### Implementation Tasks

- Add a video file field to `SessionSet`, with UUID filenames under `private_media/`.
- Upload form (multipart, through htmx in the video bottom sheet):
  - `.mp4` or `.mov` extension;
  - size ≤ 104,857,600 bytes;
  - `ftyp` at byte offset 4;
  - clear error messages, and default upload settings.
- Video bottom sheet:
  - from active workout set rows: attach, play, replace, or remove (with confirmation);
  - from the completed-workout detail page: attach only, to sets without a video (saves immediately);
  - in completed-workout edit mode: mark a video for removal (deleted on Save Changes; Cancel keeps it).
- The set's video button shows whether a video is attached. The history list shows each workout's video count.
- Ownership-checked playback view:
  - single byte-range support (206 with `Content-Range` and `Accept-Ranges`, 416 for an invalid range);
  - otherwise a full-file response;
  - correct content types.
- File cleanup, after commit:
  - a post-delete signal on sets covers direct deletes and cascades (set removal, finish cleanup, discard, workout delete, Save Changes deletions, account deletion);
  - explicit deletion of the old file on replace or remove.

### Automated Tests (TDD: security and file handling, using a temporary media directory)

- **Validation:** rejects a wrong extension, files over the size limit (the size check, without writing 100 MB), and a missing `ftyp`. Accepts valid MP4 and MOV headers.
- **Playback:**
  - the owner gets 200 with the full file;
  - `Range: bytes=0-99` returns 206 with the correct `Content-Range` and 100 bytes;
  - an open-ended range works;
  - an invalid range returns 416;
  - another user gets **404**;
  - an anonymous user is redirected to login.
- **File is deleted on:** replace, remove, set removal, finish cleanup of an unchecked set, discard, workout delete, Save Changes with a video marked or its set removed, and account deletion.
- **File is kept on:** Cancel in edit mode, and failed (invalid) uploads.
- `private_media/` is not reachable through any URL except the playback view.

### Manual Browser Verification

- [ ] Attach a real iPhone video to a set during a workout. It plays **and seeks** on the iPhone (Safari).
- [ ] Try a `.txt` renamed to `.mp4` and an oversized file: clear errors.
- [ ] Replace and remove (with confirmation). Check that the files are gone from `private_media/`.
- [ ] Attach from a finished workout's detail page. In edit mode, mark it for removal and Cancel (kept), then Save Changes (deleted).
- [ ] Second account: open the first user's video URL → 404. Logged out → login page.
- [ ] Note in the verification file whether MOV plays in desktop Chrome or Edge (known limitation).

### Acceptance Criteria

- [ ] Stories 42–45 and the video part of story 6 pass.
- [ ] Videos are private, including direct URLs. Seeking works on an iPhone.

### Definition of Done

Standard DoD, with the real-iPhone results recorded.

---

## Phase 9: Integration, Security Review, Mobile Usability, Demo Data, and Submission

> **Status: Complete** (approved by the user on December 4, 2026). Verification: `docs/verification/phase-9.md`.

**User stories:** all (regression and integration); 7 (limitation documented); FR-9 (demo data); 21 (template order, amended)

> **Change after Phase 9 manual verification (requested by the user, December 4, 2026):** templates on the Workout tab follow the user's own order, changed with Move up / Move down in each card's ⋯ menu (`POST /templates/<pk>/move/`, `training:template-move`). `WorkoutTemplate` gains a `position` field (migration `0010_template_position`, which numbers existing templates in their previous name order). New templates go last; the order is per user; the demo templates are Push, Pull, Legs. No drag-and-drop. See PRD Section 15, item 14.

### Objectives

Prove the whole app works together, is secure and comfortable on a phone, and is ready for submission from a fresh clone.

### Implementation Tasks

- **Integration tests:** a few end-to-end request flows using Django's test client:
  1. register → build template → start → log and check sets → finish → previous performance and PR in the next session → history filter → edit with Save Changes → delete;
  2. two users with full data isolation across every list and detail page, including videos.
- **Security review** (record the findings in the verification file):
  - every view and htmx endpoint is scoped to `request.user` (walk the URL list);
  - CSRF on all POSTs; logout is POST only;
  - no media routes; `DEBUG` and secret key settings from the environment;
  - `.gitignore` covers secrets, the database, and `private_media/`;
  - run Django's deployment check and note the warnings that are expected for local use.
- **Mobile usability pass** on a real phone and at 360, 390, and 430 px:
  - every screen against the Option A prototype;
  - touch targets, contrast, labels on icon buttons;
  - no horizontal scrolling;
  - only small fixes; no new features.
- **Demo data:** a management command that creates (or re-creates) a demo account with templates and several weeks of finished workouts (no videos), printing the login.
- **README.md:**
  - purpose and features;
  - the stack;
  - setup from a fresh clone (uv sync, migrate, demo data command, create a superuser, runserver on `0.0.0.0`, open on a phone on the LAN);
  - running tests and Ruff;
  - project structure;
  - links to the PRD, plan, design decisions, research, prototypes, and verification records;
  - known limitations (no self-service password recovery, local only, MOV/HEVC desktop playback, old MOV rejected).
- **Submission readiness:**
  - fresh clone into a new folder: follow the README exactly, then run the tests and Ruff;
  - confirm every PRD story in a final coverage checklist (`docs/verification/phase-9.md`);
  - final `PROMPTS.md` entry.
- **Do not create `REFLECTION.md`.** The user writes it in their own words after implementation.

### Automated Tests

- The integration flows above.
- The demo data command runs twice without errors and produces a usable account.
- The full suite passes on a fresh clone.

### Manual Browser Verification

- [ ] Fresh-clone setup works exactly as written in the README.
- [ ] Demo account: walk every tab and every screen on a real phone. Everything matches Option A.
- [ ] Two-account privacy spot-check, including video URLs.
- [ ] Story-by-story checklist: all 48 stories (1–47 plus 24a) marked pass, with notes.

### Acceptance Criteria

- [ ] All PRD user stories pass. The PRD's project-level definition of done (Section 16) is met.
- [ ] The README lets a reviewer set up, run, test, and explore with demo data.
- [ ] No dependencies beyond those approved. Ruff is clean. All tests pass.
- [ ] The repository is public on GitHub with the application, documentation, verification records, and tests. `REFLECTION.md` is left for the user.

### Definition of Done

Standard DoD, plus the fresh-clone check and the final story coverage checklist.
