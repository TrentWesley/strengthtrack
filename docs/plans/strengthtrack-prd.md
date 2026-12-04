# StrengthTrack — Product Requirements Document

**Status:** Approved by the user on December 3, 2026, with three changes (Section 15, items 7, 10, and 13) · **Session:** 5 (`PROMPTS.md`) · **Amended** December 4, 2026, after Phase 9 manual verification: user-controlled template order (Section 15, item 14; story 21)

**Sources:** `docs/plans/strengthtrack-design-decisions.md` (approved design), `docs/research/strengthtrack-research.md` (technical research), `docs/prototypes/` (approved UI: Option A, Minimalist Cards), and `PROMPTS.md` (Sessions 1–4).

This PRD consolidates those approved materials. Where it settles a detail they left open, the decision is marked **[PRD decision]** and summarized in Section 15 for review. Nothing here changes an approved decision.

---

## 1. Problem Statement

Lifters who train consistently need to know what they did last time so they can beat it. That is progressive overload. At the gym, between sets, with one hand on a phone, most tracking tools get in the way:

- They are cluttered with statistics, social feeds, and settings.
- They make you rebuild the same workout every session.
- They bury last session's numbers.
- They don't let you attach a video of a lift to the exact set it belongs to, so form review lives in a separate camera roll with no context.

The product owner has trained for over six years and wants a tool they would enjoy using themselves. It should be private, fast to log with, and focused only on what matters during training.

## 2. Solution

StrengthTrack is a private, mobile-first, dark-themed web app for logging strength training. A user:

- builds reusable **workout templates** (exercises, planned set counts, rep targets, and optional RPE targets);
- starts a **workout session** from a template (or empty), which generates set rows automatically;
- logs **weight, reps, and RPE** per set and checks each set off when it is done;
- sees, next to every set, **what they did in the matching set last time**, and can open an exercise's recent history and personal records in a slide-up panel without leaving the workout;
- gets a **provisional PR badge** the moment a checked set beats a record (records become official when the workout is finished);
- attaches a **private video** to any set for form review;
- reviews and edits **workout history**, and manages a library of built-in and **custom exercises**.

The app runs locally (Django + SQLite) and is reached from a phone over the local network. It is submitted as a public GitHub repository with documentation and tests.

## 3. Objectives

1. Make logging a set fast: open the workout, type weight and reps, tap ✓.
2. Show previous performance per set, per exercise, across all templates, so progressive overload is effortless.
3. Keep every user's data and videos strictly private.
4. Stay simple: a clean, minimal interface with three tabs and no analytics, graphs, or social features.
5. Meet the course requirements:
   - one-to-many and many-to-many relationships;
   - validated CRUD;
   - search, sorting, filtering, and pagination;
   - tested business logic beyond CRUD;
   - file uploads;
   - HTMX interactions;
   - automated tests and recorded manual verification.

## 4. Target Users

- **Primary:** an experienced recreational lifter (the product owner) who follows a repeating split (for example Push/Pull/Legs), trains with barbells, dumbbells, machines, and bodyweight, thinks in pounds, uses RPE, and records lift videos on an iPhone.
- **Secondary:** any lifter with their own private account (classmates, friends) using the same local deployment.
- **Administrator:** the person running the app, who can use Django admin to reset a forgotten password and manage built-in exercises.
- **Context of use:** standing in a gym, phone in one hand, 1–3 minutes between sets, sometimes with poor connectivity. The phone reaches the laptop over Wi-Fi, and the app needs no internet.

---

## 5. User Stories and Acceptance Criteria

Acceptance criteria (AC) are written so each can be tested automatically or checked manually.

### 5.1 Accounts

1. **As a new lifter, I want to register with my email and a password, so that I have a private account.**
   - AC: Registration asks for email, password, and password confirmation.
   - AC: The email is stored lowercased and must be unique regardless of case.
   - AC: Django's four default password validators apply.
   - AC: On success, the user is logged in and lands on the Workout tab.
2. **As a lifter, I want to log in with my email and password, so that I can reach my data.**
   - AC: Login works with any capitalization of the email.
   - AC: A wrong email or password shows a single generic error.
3. **As a lifter, I want to stay logged in on my phone, so that I don't type a password at the gym.**
   - AC: Sessions last a fixed 30 days from login. They are not extended on every visit.
4. **As a lifter, I want to log out, so that I can end my session on a shared device.**
   - AC: Logout uses a POST form with CSRF protection.
   - AC: Afterward, every app page redirects to login.
5. **As a lifter, I want to change my password, so that I can keep my account secure.**
   - AC: The form requires the current password and a new password twice.
   - AC: The validators apply, and the user stays logged in afterward.
6. **As a lifter, I want to delete my account, so that all my data is removed.**
   - AC: Deletion requires entering the current password in a confirmation step.
   - AC: On success, the user is logged out and all of their data is deleted: templates, sessions, sets, custom exercises, and video files on disk.
7. **As a lifter who forgot my password, I want to know what to do, so that I'm not stuck.**
   - AC: The login page states that the administrator can reset the password.
   - AC: Self-service recovery is a documented limitation.

### 5.2 Exercise Library

8. **As a lifter, I want a built-in list of about 75 common exercises, so that I can log immediately.**
   - AC: The built-in exercises exist after migrations.
   - AC: They are shared by all users and read-only for users.
9. **As a lifter, I want to search exercises by name, so that I find one quickly.**
   - AC: Search matches part of the name, ignoring case.
   - AC: Results update as I type (HTMX, with a short delay) without a full page reload.
10. **As a lifter, I want to filter exercises by muscle group and equipment, so that I can browse.**
    - AC: The filters combine with search and with each other.
    - AC: Search, filters, sort, and page appear in the URL, so the results can be reloaded or shared.
11. **As a lifter, I want to sort the library, so that I can scan it my way.**
    - AC: Sort options are Name A–Z (default) and Name Z–A. **[PRD decision]**
12. **As a lifter, I want the library paginated, so that the list stays fast and readable on a phone.**
    - AC: 25 exercises per page, with Previous/Next controls and "Page X of Y".
    - AC: Search, filter, and sort persist across pages. **[PRD decision]**
13. **As a lifter, I want to create a private custom exercise, so that I can log lifts the library lacks.**
    - AC: Fields are name (required), muscle group (required), equipment (required), and description (optional).
    - AC: The name must be unique, ignoring case, among built-in exercises and the user's own custom exercises.
    - AC: Other users never see it.
14. **As a lifter, I want to edit my custom exercise, so that I can fix its details.**
    - AC: The same validation as create applies.
    - AC: Built-in exercises show no edit controls, and direct edit URLs return 404.
15. **As a lifter, I want to delete a custom exercise I no longer need, without losing history.**
    - AC: If no workout and no template references it, it is permanently deleted after confirmation.
    - AC: Otherwise the user is told it will be archived, and on confirmation it is archived.
16. **As a lifter, I want to view and restore archived exercises, so that archiving is reversible.**
    - AC: A "Show archived" toggle lists only the user's archived exercises.
    - AC: Restore makes the exercise available in pickers again.
    - AC: Archived exercises never appear in exercise pickers.
17. **As a lifter, I want an exercise detail page, so that I can see my records and recent work.**
    - AC: It shows the name, muscle group, equipment, and description.
    - AC: It shows personal records (Section 9.4) and the last five completed sessions with their completed sets.
    - AC: Empty values show "—".

### 5.3 Workout Templates

18. **As a lifter, I want to create a named template with ordered exercises, so that I can start my split quickly.**
    - AC: Each template exercise has a set count, a rep target (single number or range), and an optional target RPE (single value or range).
    - AC: Validation follows Section 9.1.
    - AC: The same exercise cannot appear twice in one template.
19. **As a lifter, I want to reorder template exercises with up/down buttons, so that the order matches my training.**
    - AC: Up and down buttons swap neighbors. There is no drag-and-drop.
    - AC: The first item has no working "up" and the last has no working "down".
20. **As a lifter, I want to edit and delete templates, so that my plans stay current.**
    - AC: Editing never changes past sessions.
    - AC: Deleting requires confirmation and leaves past sessions intact.
21. **As a lifter, I want to see my templates on the Workout tab, so that starting is one tap.**
    - AC: Each template card shows the name, exercise count, total planned sets, and exercise names.
    - AC: Each card has Start, plus a ⋯ menu with Edit, Move up, Move down, and Delete (Move up is not shown on the first card, Move down not on the last).
    - AC: Templates appear in the user's own order, kept across refreshes and logins; a new template goes last. Each user's order is private. **[Changed by the user after Phase 9 manual verification; previously sorted by name.]**
22. **As a lifter, I want to be told when a template contains an archived exercise, so that I can fix it.**
    - AC: The card marks the archived exercise.
    - AC: Start is blocked with a message naming it until it is removed or replaced (replacing means removing it and adding another).

### 5.4 Active Workout Logging

23. **As a lifter, I want to start a workout from a template, so that my sets are ready to fill.**
    - AC: Starting copies the template's exercises, order, and targets into the session and generates the planned number of empty set rows.
    - AC: Later template edits do not affect the session.
24. **As a lifter, I want to start an empty workout, so that I can train without a plan.**
    - AC: The session is named "Workout" by default and starts with no exercises.
24a. **As a lifter, I want to rename a workout, so that my history says what I trained.**
    - AC: Tapping the workout name in the header of the active workout (or in edit mode for a completed workout) makes it editable.
    - AC: Names are required and up to 100 characters.
    - AC: In an active workout the new name autosaves; in edit mode it is saved with Save Changes.
25. **As a lifter, I want only one active workout at a time, so that nothing gets confused.**
    - AC: While a session is active, Start buttons are disabled and the Workout tab shows Resume Workout.
    - AC: The database also enforces one active session per user.
26. **As a lifter, I want my progress to save automatically, so that closing the app loses nothing.**
    - AC: Each field saves when it changes (HTMX) and a "Saved" indicator appears.
    - AC: An invalid value is not saved and shows an inline error. **[PRD decision]**
    - AC: Reopening the app returns to the active session with all saved values.
27. **As a lifter, I want to see last time's matching set next to each row, so that I know what to beat.**
    - AC: Each row shows the same set number from the most recent completed session containing at least one checked set of that exercise, from any template.
    - AC: The format is `225 × 5 @8`, with the `@` part omitted when RPE was not recorded.
    - AC: When there is no match, the row shows "—".
    - AC: The exercise header shows that session's date, or "No previous workout".
28. **As a lifter, I want to check off a set when it is done, so that only real sets count.**
    - AC: Checking requires valid weight (≥ 0, up to 2 decimals) and reps (whole number ≥ 1). RPE is optional.
    - AC: Invalid sets show errors and stay unchecked.
    - AC: Checked rows are tinted green.
    - AC: Checking and unchecking update only that row (HTMX).
29. **As a lifter, I want to uncheck and correct a set, so that mistakes don't count.**
    - AC: Unchecking is allowed at any time during the session, and checked sets can also be edited.
    - AC: Provisional PR badges for that exercise are recalculated after any check, uncheck, or edit.
30. **As a lifter, I want to add sets and remove any individual set, so that I can adjust on the fly.**
    - AC: "Add set" appends an empty row to the exercise.
    - AC: In **Edit layout** mode (from the workout header ⋯ menu), each set row shows a small ✕ in place of its video button. Tapping it removes that set.
    - AC: Removing a set that is checked, has any entered values, or has a video asks for confirmation. An empty unchecked set is removed immediately.
    - AC: The remaining sets are renumbered 1..n.
    - AC: An exercise keeps at least one set. To go below that, remove the exercise.
    - AC: The template is never changed.
31. **As a lifter, I want to add, remove, and reorder exercises in a workout, so that the session reflects what I actually did.**
    - AC: "Add exercise" opens a searchable bottom-sheet picker. Exercises already in the session are shown as "Already added" and cannot be picked.
    - AC: Removing an exercise asks for confirmation.
    - AC: Edit layout mode shows up/down/remove controls on each exercise and the ✕ on each set.
32. **As a lifter, I want to see a PR badge when a checked set beats a record, so that I notice progress immediately.**
    - AC: The badge follows Section 9.5: check order, strict improvement, and the first qualifying set establishes a record.
    - AC: The badge names the record types (for example "New PR · 5RM, Est. 1RM").
33. **As a lifter, I want to open an exercise's history and records mid-workout, so that I can decide my next set.**
    - AC: The history button opens a slide-up sheet with the records and last five completed sessions.
    - AC: Closing it returns to the unchanged workout.
34. **As a lifter, I want to finish my workout, so that it is saved to history and PRs become official.**
    - AC: Finish requires at least one checked set; otherwise it shows an error.
    - AC: A confirmation says unchecked sets (and any videos on them) will be discarded. **[PRD decision]**
    - AC: Finishing sets the end time, deletes unchecked sets and any exercises left with no sets, and opens the workout's detail page.
35. **As a lifter, I want to discard a workout, so that an accidental start doesn't pollute history.**
    - AC: Discarding requires confirmation, then deletes the session, its sets, and its videos.

### 5.5 Workout History

36. **As a lifter, I want to browse my completed workouts, so that I can review my training.**
    - AC: Only the user's own finished sessions are listed, newest first by default.
    - AC: Each card shows the name, date, exercise count, completed set count, duration, and number of videos.
37. **As a lifter, I want to sort and filter history, so that I can find a past workout.**
    - AC: Sort options are Newest first and Oldest first.
    - AC: An exercise filter shows only workouts containing a chosen exercise (this uses the session–exercise many-to-many relationship).
    - AC: Both are kept in the URL. **[PRD decision]**
38. **As a lifter, I want history paginated, so that it stays fast as it grows.**
    - AC: 20 workouts per page, with Previous/Next controls, keeping sort and filter. **[PRD decision]**
39. **As a lifter, I want to open a past workout, so that I can see every set and video.**
    - AC: The detail page shows the date, time range, and each exercise with its completed sets and video buttons.
40. **As a lifter, I want to edit a past workout, so that I can fix typos.**
    - AC: Edit opens the workout in **edit mode**: the same card layout, but changes are **not** autosaved.
    - AC: In edit mode the user can rename the workout, change weight, reps, and RPE, check and uncheck sets, add sets and exercises, reorder exercises, and mark sets, exercises, or videos for removal. Items marked for removal are shown struck through with an Undo.
    - AC: Nothing is written until the user taps **Save Changes**. Save Changes validates everything, then in one transaction applies the edits and permanently deletes the marked items, any sets left unchecked, exercises left with no sets, and the videos on deleted sets or marked for removal.
    - AC: Save Changes is blocked with a message (suggesting the user delete the workout instead) if no checked sets would remain.
    - AC: **Cancel** discards all pending changes and deletes nothing. If there are unsaved changes, Cancel asks for confirmation first.
    - AC: Records and previous performance reflect the saved changes.
41. **As a lifter, I want to delete a past workout, so that bad data is gone.**
    - AC: Deleting requires confirmation and removes the session, its sets, and its video files.
    - AC: Records and previous performance are recalculated.

### 5.6 Videos

42. **As a lifter, I want to attach a video to a set, so that I can review my form.**
    - AC: The video button on any set of the active workout, or on a completed set on a past workout's detail page, opens a bottom sheet with a file picker limited to MP4 and MOV.
    - AC: Attaching a video to a set that has none saves immediately, because nothing is removed.
    - AC: The server rejects files over 100 × 1024 × 1024 bytes, files with another extension, and files without an `ftyp` box at byte offset 4, each with a clear message.
    - AC: The set allows one video.
43. **As a lifter, I want to play my video on my phone, including seeking, so that I can study the lift.**
    - AC: The sheet plays the video with the browser's built-in player.
    - AC: The video URL supports HTTP Range requests (206 Partial Content), so iOS Safari can play and seek.
44. **As a lifter, I want to replace or remove a video, so that only the right clip is kept.**
    - AC: In the active workout, replacing deletes the old file, and removing asks for confirmation and deletes the file.
    - AC: For a completed workout, removing or replacing a video happens only through edit mode: the video is marked for removal and its file is deleted on Save Changes. (A replacement is attached from the detail page after saving.) Cancel keeps the video.
    - AC: The set's video button shows whether a video is attached.
45. **As a lifter, I want my videos to be private, so that no one else can watch them.**
    - AC: Videos are stored outside any public URL.
    - AC: The video URL requires login and ownership. Other users get 404, and logged-out users are redirected to login.
    - AC: Video files are deleted from disk when their set, session, or account is deleted.

### 5.7 Navigation and Layout

46. **As a lifter, I want three bottom tabs, so that every core area is one tap away.**
    - AC: The tabs are Workout, History, and Exercises, each with an icon and a label.
    - AC: The header has an account icon.
    - AC: When a session is active, the Workout tab opens it directly.
47. **As a lifter, I want the app to fit my phone, so that I never scroll sideways.**
    - AC: Every screen works at 360 px width with no horizontal scrolling.
    - AC: Inputs use 16 px text and numeric keyboards (`inputmode`).

---

## 6. Functional Requirements

**FR-1 Accounts.**
- Email-based registration, login, POST logout, password change, and password-confirmed account deletion.
- Fixed 30-day sessions.
- Django admin can reset passwords.

**FR-2 Exercise library.**
- About 75 built-in, read-only exercises.
- Custom exercises: create, read, update, and delete-or-archive, plus restore.
- Search, filters, sort, and pagination.

**FR-3 Templates.**
- Create, read, update, and delete templates.
- Ordered exercises with set count, rep target, and optional RPE target, reordered with up/down buttons.
- No duplicate exercises in a template.

**FR-4 Sessions.**
- Start from a template or empty; only one active session per user.
- Autosave every field.
- Rename sessions (default name "Workout" for empty workouts).
- Check and uncheck sets; add sets and remove any individual set; add, remove, and reorder exercises.
- Finish or discard, plus delete of completed sessions and edit of completed sessions through an explicit Save Changes or Cancel.

**FR-5 Previous performance.**
- Matched set by set from the most recent qualifying completed session.
- Shown in each row and in the exercise header.

**FR-6 Personal records.**
- Computed on demand from completed sets in completed sessions.
- Shown in the exercise detail page and the history sheet.
- Provisional PR badges during a session.

**FR-7 History.**
- List with sort, exercise filter, and pagination; detail; edit; delete.

**FR-8 Videos.**
- Upload, play (with Range support), replace, and remove.
- Strictly private, with files cleaned up on every kind of deletion.

**FR-9 Demo data.**
- A management command creates a demo account with templates and several weeks of completed workouts (no videos), so a reviewer can explore immediately. **[PRD decision]**

## 7. Nonfunctional Requirements

**Simplicity.**
- No features beyond this PRD.
- No Python dependencies beyond Django (Ruff stays a dev dependency).
- htmx 2.0.11 and Bootstrap 5.3.9 (CSS plus the JS bundle) are vendored as static files with their licenses.

**Platform.**
- Python 3.14, Django 6.1, SQLite.
- Runs locally with `runserver`, reachable from a phone on the same network.
- No internet access needed at runtime.

**Mobile-first UI.**
- Every screen works from 360 px to 430 px wide with no horizontal scrolling.
- Touch targets are about 40 px or larger.
- Inputs use 16 px text, with `inputmode="decimal"` or `"numeric"` instead of `type="number"`.

**Performance.**
- The active workout screen renders with a small, fixed number of database queries regardless of exercise count (no N+1 queries).
- List pages are paginated.

**Security.**
- Login required everywhere except login and registration, with Django's login-required middleware as a safety net.
- Every query is scoped to the logged-in user, and other users' objects return 404.
- CSRF on every POST, including HTMX requests (token sent in a header).
- Private media with an ownership-checked video view.
- Secrets and local data are not committed.

**Data integrity.**
- Database constraints back the key rules: one active session; no duplicate exercises in a template or session; valid ranges; a completed set has weight and reps; unique exercise names.
- Multi-step writes (starting a session, finishing, account deletion) run in transactions.

**Accessibility.**
- Every input has a label or aria-label, and icon buttons have aria-labels.
- Text contrast is sufficient on dark backgrounds.
- Completed state is shown by more than color (the ✓ icon).

**Feedback.**
- Every save shows "Saved", and every validation error appears inline next to its field.
- Destructive actions always confirm.

**Maintainability.**
- Ruff lint and format pass.
- Clear app boundaries, with business rules in small, testable functions separate from views.

**Documentation.**
- README covers setup, running, the demo data command, tests, phone access, and limitations.
- `PROMPTS.md` and `docs/verification/` are kept current.

---

## 8. Database Models and Relationships

### 8.1 Models

| Model | Purpose | Key fields |
|---|---|---|
| **User** | Custom user model, email as the login field (set before the first migration) | email (unique, stored lowercase), password; no username or name fields |
| **Exercise** | Built-in (no owner) or custom (owned by a user) | owner (optional → User), name, muscle group (choice), equipment (choice), description (optional), archived flag |
| **WorkoutTemplate** | A reusable plan | user → User, name, position (the user's own order on the Workout tab), exercises (many-to-many → Exercise through TemplateExercise) |
| **TemplateExercise** | Intermediary: an exercise in a template | template → WorkoutTemplate, exercise → Exercise, position, set count, rep min, rep max, RPE min (optional), RPE max (optional) |
| **WorkoutSession** | One workout, active or completed | user → User, name (renameable), started at, finished at (empty = active), check counter, exercises (many-to-many → Exercise through SessionExercise) |
| **SessionExercise** | Intermediary: an exercise in a session, with copied targets | session → WorkoutSession, exercise → Exercise, position, rep min/max (optional), RPE min/max (optional) |
| **SessionSet** | One set | session exercise → SessionExercise, position (= set number), weight (optional), reps (optional), RPE (optional), completed flag, completed order (optional), video file (optional) |

### 8.2 Relationships

**One-to-many:**
- User → WorkoutTemplates, WorkoutSessions, and custom Exercises
- WorkoutTemplate → TemplateExercises
- WorkoutSession → SessionExercises
- SessionExercise → SessionSets

**Many-to-many:**
- WorkoutTemplate ↔ Exercise, through **TemplateExercise**
- WorkoutSession ↔ Exercise, through **SessionExercise**

Both are declared as many-to-many fields with explicit intermediary models. Ordered display and editing use the intermediary rows, ordered by position. Relationship queries use the many-to-many fields, for example the history exercise filter ("sessions containing Bench Press") and the reference check before deleting an exercise.

### 8.3 Deletion Behavior

- **Deleting a user** cascades to their templates, sessions, sets, and custom exercises. A deletion signal, run after the transaction commits, removes video files.
- **Deleting a template** cascades to its template exercises. Sessions are unaffected.
- **Deleting a session** cascades to its session exercises and sets, and the signal removes their videos.
- **Exercise references** use **RESTRICT** from both TemplateExercise and SessionExercise:
  - A referenced exercise cannot be deleted directly. The app archives it instead.
  - Account deletion still works, because the referencing rows are deleted in the same cascade.
  - PROTECT is not used, because it would block account deletion.
- **Never use database-level cascades.** They skip the signals that clean up video files.

### 8.4 Constraints

- One active session per user: a partial unique constraint where finished at is empty.
- Unique (template, exercise) and unique (session, exercise).
- Rep min ≤ rep max. RPE min and max are both set or both empty, with min ≤ max.
- Set weight ≥ 0 when present, and reps ≥ 1 when present.
- A completed set must have weight and reps.
- Exercise names are unique, ignoring case, per owner and among built-ins. Clashes between a custom name and a built-in name are checked in the form, because a single constraint can't express that rule.

### 8.5 Field Choices **[PRD decision]**

- **Muscle groups:** Chest, Back, Shoulders, Biceps, Triceps, Quads, Hamstrings, Glutes, Calves, Core. (These match the prototype. "Forearms" and similar can be added later if needed.)
- **Equipment:** Barbell, Dumbbell, Machine, Cable, Bodyweight, Other.
- **Numeric fields:**
  - Weight: decimal up to 9,999.99 with 2 decimal places.
  - RPE: decimal with 1 decimal place.
  - Set count, reps, and rep targets: small positive whole numbers.
- **Built-in exercises:** about 75, loaded by a data migration so they exist in every database, including test databases. They are spread across all muscle groups and equipment types and centered on common barbell, dumbbell, machine, cable, and bodyweight lifts. The exact list is reviewed during implementation.

---

## 9. Business Logic and Validation Rules

### 9.1 Validation

| Field | Rule | Error message (example) |
|---|---|---|
| Weight | Blank or a number ≥ 0 with at most 2 decimals, maximum 9,999.99 | "Weight must be 0 or more (up to 2 decimals)." |
| Reps | Blank or a whole number from 1 to 100 **[PRD decision: upper bound]** | "Reps must be a whole number from 1 to 100." |
| RPE | Blank or 1–10 in 0.5 steps **[PRD decision]** | "RPE must be 1–10 in 0.5 steps." |
| Check a set | Weight and reps present and valid | Field errors shown, set stays unchecked |
| Template set count | Whole number from 1 to 20 **[PRD decision]** | "Sets must be 1 to 20." |
| Template rep target | Min and max are whole numbers from 1 to 100, min ≤ max; single target = same value in both boxes | "The low end can't exceed the high end." |
| Template RPE target | Both blank, or both 1–10 in 0.5 steps with min ≤ max | "Fill both RPE boxes or neither." |
| Template | Name required (up to 100 characters); at least one exercise; no duplicates | — |
| Workout name | Required, up to 100 characters | "Give the workout a name." |
| Exercise | Name required (up to 100 characters), unique ignoring case among visible exercises; muscle and equipment required | "An exercise named 'Bench Press' already exists." |
| Video | Extension mp4/mov; size ≤ 104,857,600 bytes; `ftyp` at byte offset 4 | "This video format is not supported. Please upload an MP4 or MOV video recorded on a modern phone or camera." |

- **Autosave:** each field is validated on save. Invalid values are rejected with an inline error (HTTP 422, which htmx is configured to display), and the previously saved value is kept. Because invalid values are never stored, editing a checked set can never leave it invalid. **[PRD decision]**
- **Session template targets** are copied at start. Exercises added during a session have no targets.

### 9.2 Session Lifecycle

- **Start:**
  - Blocked if the user has an active session.
  - Blocked if the template contains an archived exercise.
  - Otherwise, in one transaction: create the session, copy the exercises and targets in order, and create the planned empty sets.
- **Finish:**
  - Requires at least one checked set.
  - In one transaction: delete unchecked sets (and their video files), delete exercises left with no sets, and set finished at.
- **Discard:** delete the session, its sets, and its videos.
- **Edit a completed session:**
  - Edit mode never writes until **Save Changes**. The page holds all pending changes (a form with one row per set; added rows and removal marks are handled on the page).
  - Save Changes validates all values with the same rules as logging, then in one transaction applies the edits; deletes marked sets, marked exercises, unchecked sets, and exercises left with no sets; and deletes the affected video files after commit. It is blocked if no checked sets would remain.
  - **Cancel** discards pending changes without touching stored data.
- **Remove an individual set (active session):** deletes that set (and its video) after confirmation when it is checked, has values, or has a video.
- **Positions** are renumbered 1..n after removals, so set numbers stay contiguous for previous-performance matching.

### 9.3 Previous Performance

- **Qualifying session:** the most recent session (by start time) that is finished, belongs to the user, is not the current session, and has at least one checked set of the exercise.
- **Row match:** row *n* shows the qualifying session's completed set at position *n*, or "—" if there is none.
- **Header:** shows the qualifying session's date, or "No previous workout".
- **History panel:** shows the last five qualifying sessions with their completed sets.
- **Queries:** the active workout screen loads previous performance for all exercises in a small, fixed number of queries (a subquery for each exercise's latest qualifying session, then one query for those sets).

### 9.4 Personal Records

- **Source:** computed in Python with exact decimals from the completed sets of finished sessions for one user and one exercise. Records are never stored, so edits and deletions are reflected automatically.
- **Records:**
  - **Heaviest weight:** the highest weight among sets with weight > 0.
  - **Best weight per exact rep count 1–12:** sets with weight > 0.
  - **Most reps:** the most reps in a single set, at any weight including 0.
  - **Estimated 1RM:**
    - weight > 0 only;
    - 1 rep → the weight itself;
    - 2–10 reps → weight × (1 + reps / 30) (Epley);
    - more than 10 reps → no estimate.
    - It is labeled "Estimated" and displayed rounded to 0.1 lb.
- **Not considered:** RPE.
- **Display:** the date each record was set appears next to it on the exercise detail page.
- **Implementation note:** do not compute Epley in SQL. SQLite integer division makes reps / 30 equal 0.

### 9.5 Provisional PR Badges

1. Start from the official records, which come only from finished sessions.
2. Process the session's checked sets of that exercise **in check order** (each check gets the session's next check-order number).
3. A set earns a badge for each record type it **strictly beats**, or establishes when no record of that type exists yet. That set then updates the running record, so later sets must beat it.
4. Ties never earn a badge.
5. Badges are recalculated after every check, uncheck, or edit.
6. Records become official only when the session is finished.

### 9.6 Exercise Delete-or-Archive

- **Delete:** a custom exercise with no template references and no session references (active or finished) is deleted permanently, after confirmation.
- **Archive:** otherwise it is archived, also after confirmation. Archived exercises are hidden from pickers and searchable only under "Show archived", and they can be restored.
- **Built-in exercises** can never be edited, deleted, or archived by users.

---

## 10. Authentication, Authorization, and Video Privacy

**Authentication:**
- A custom email-based user model and Django's built-in login, logout (POST only), and password-change views.
- Registration and account-deletion forms.
- 30-day fixed session cookie and the four default password validators.

**Authorization:**
- Every view requires login (login-required middleware, with explicit exemptions for login and registration only).
- Every object lookup filters by the current user: templates, sessions, session exercises, sets, and custom exercises.
- Built-in exercises are readable by everyone and editable by no one.
- Another user's object returns **404**, never 403, so its existence isn't revealed.
- HTMX endpoints follow the same rules.

**Video privacy:**
- **Storage:** files live in a private media directory that is never served as static or media URLs and is excluded from Git. Filenames are random (UUIDs), never the user's original name.
- **Serving:**
  - Videos are served only by an authenticated view that looks up the set filtered by the current user.
  - The view supports single byte-range requests (206 with `Content-Range` and `Accept-Ranges`, 416 for invalid ranges) and falls back to a normal full-file response.
- **Upload handling:** default upload settings are used, so large files are streamed to a temporary file rather than held in memory. Validation is done in the form.
- **Cleanup:** files are deleted after commit when a set is deleted (directly or by cascade), when a video is replaced or removed, and when an account is deleted.

---

## 11. HTMX Interactions

All HTMX requests send the CSRF token in a header set once on the page body. Partial responses use Django's built-in template partials. htmx is configured so 422 validation responses are displayed.

| Interaction | Behavior |
|---|---|
| Autosave a set field | Saves the field on change, without replacing the input (keeps focus), and updates the "Saved" indicator or inline error |
| Check / uncheck a set | Re-renders that exercise card's set rows (row state and PR badges) |
| Add set / remove a set (Edit layout ✕) | Re-renders the exercise card, with set numbers renumbered |
| Reorder / remove exercise (Edit layout) | Re-renders the exercise list |
| Rename workout | Saves the name inline (active workout only) |
| Edit mode for a completed workout | No autosave. Add-set rows and removal marks (struck through, with Undo) are handled on the page; one Save Changes request submits everything, and Cancel discards it |
| Add exercise picker | Bottom sheet with live search (short delay); picking adds the exercise card |
| Exercise history sheet | Loads records and the last 5 sessions into a bottom sheet; the workout stays in place |
| Video sheet | Upload (multipart), remove, and replace inside the bottom sheet; the set's video button updates |
| Library search / filter / sort | Re-renders the result list and pagination, and updates the URL |
| History sort / filter / pagination | Re-renders the list and updates the URL |
| Template editor | Add, remove, and reorder exercises without a full reload |

Pages also work as normal full-page requests, so reloading any URL shows correct, current state.

---

## 12. Approved UI Design (Option A — Minimalist Cards)

The approved prototype in `docs/prototypes/` (variant A) is the visual reference.

**Theme:**
- Dark only: near-black page background, charcoal header and tab bar, dark grey cards and inputs, white and light-grey text, and subtle 1 px borders.
- **Green** only for completed sets and PRs; **red** only for errors and destructive actions.
- No gradients, decorative graphics, bright colors, or non-essential animation.
- No light mode.

**Layout:**
- **Cards** for each exercise, template, workout, and library item.
- Rounded corners and comfortable spacing.

**Components:**
- **Set rows:**
  - Columns: set number · previous (`225 × 5 @8`) · weight · reps · RPE · video button · separate ✓ button.
  - Completed rows are tinted green, with a green "New PR · …" label under the row.
  - Inline red errors.
- **Panels:** history and records, video, and the exercise picker open as **slide-up bottom sheets** over the current screen (Bootstrap's offcanvas component). Confirmations use small centered dialogs.
- **Buttons:** primary actions are near-white with dark text; secondary actions are dark grey; destructive actions use red text or a red outline.
- **Menus:** ⋯ menus hold Edit and Delete for templates and custom exercises, and Edit layout and Discard in the workout header. Finish is a primary button in the workout header; the workout name in the header is tappable to rename.
- **Edit layout mode:** shows up/down/remove on each exercise card and a small ✕ in place of each set's video button.
- **Completed-workout edit mode:** the same cards with a sticky bottom bar holding Cancel and Save Changes; items marked for removal appear struck through with Undo.

**Navigation:**
- Three bottom tabs with icons and labels: Workout, History, Exercises.
- Account icon in the header.
- Back arrows on sub-pages.

**Typography:** the system font stack, tabular figures for numbers, and 16 px inputs.

**Icons:** a few small inline SVG icons (check, video, clock, more, user, arrows). No icon library.

---

## 13. Testing and Verification Requirements

### 13.1 Automated Tests

Tests use Django's built-in test runner, written test-first with `/tdd` where appropriate. They cover at least:

- **Accounts:**
  - registration with case-insensitive unique email;
  - login with mixed-case email;
  - logout requires POST;
  - password change;
  - account deletion requires the correct password and removes all data and video files;
  - the 30-day session setting.
- **Authorization:**
  - every user-owned view and HTMX endpoint returns 404 for another user's objects;
  - logged-out requests redirect to login;
  - built-in exercises can't be edited or deleted.
- **Video privacy and handling:**
  - the owner gets 200, another user 404, and a logged-out user a redirect;
  - Range requests return 206 with correct headers and bytes; invalid ranges return 416;
  - oversized, wrong-extension, and missing-`ftyp` files are rejected;
  - files are deleted on replace, remove, set deletion, session deletion, discard, finish cleanup, Save Changes in edit mode, and account deletion;
  - Cancel in edit mode deletes no files.
- **Validation:** weight, reps, RPE, template targets and ranges, unique names (including custom versus built-in clashes), and the database constraints.
- **Session lifecycle:**
  - only one active session;
  - start copies the template and generates sets;
  - template edits don't affect sessions;
  - start is blocked by archived exercises;
  - finish requires a checked set and cleans up unchecked sets;
  - discard;
  - renaming (validation, autosave in active sessions);
  - removing an individual set (confirmation rules, renumbering, video deletion);
  - completed-workout edit mode: nothing is written before Save Changes; Save Changes applies edits and deletions in one transaction and deletes videos; Cancel deletes nothing; Save Changes is blocked when no checked sets would remain;
  - positions are renumbered.
- **Previous performance:**
  - most recent qualifying session;
  - unchecked sets, unfinished sessions, and the current session are ignored;
  - matching by set number;
  - "—" when there is no match;
  - works across templates;
  - the query count on the workout screen stays fixed as exercises are added.
- **Personal records:**
  - each record type;
  - Epley range and singles;
  - zero-weight handling;
  - ties;
  - recalculation after edits and deletes.
- **Provisional badges:** check order, first set establishes a record, later sets must beat earlier ones, recalculation after uncheck or edit, and official only after finish.
- **Delete-or-archive and restore.**
- **List features:** search, filters, sort, and pagination (including parameters kept across pages) for the library and history.

### 13.2 Code Quality

- Ruff lint and Ruff format checks pass, with no warnings.

### 13.3 Manual Browser Verification

Recorded in `docs/verification/` with the date, device or browser, steps, and actual results (pass/fail and notes). Each phase is verified before the next one starts. Checks include:

- Browser device mode at 360, 390, and 430 px: no horizontal scrolling, readable rows, and the dark theme matching the prototype.
- A real phone on the local network:
  - numeric keyboards;
  - no input zoom;
  - autosave and Resume after closing the browser;
  - recording or uploading an iPhone video, then playing and seeking it.
- Every HTMX interaction in Section 11: correct partial updates, "Saved" feedback, inline errors, and confirmations.
- Two-account privacy check: try the other user's URLs, including video URLs.

---

## 14. Out of Scope and Known Limitations

**Out of scope:**
- Prescribed weights, percentages, or progression rules.
- Kilograms and unit conversion.
- Rest timers, background timers, and automatic session expiry.
- Graphs, analytics, and statistics beyond the defined records.
- Social or sharing features.
- Email (verification or password recovery), social login, usernames, and profile pictures.
- Video compression, conversion, thumbnails, in-app recording, and analysis tools.
- Drag-and-drop.
- PWA, home-screen manifest, offline mode, React, or any separate frontend.
- Light mode.
- Cloud hosting or storage, PostgreSQL, and deployment infrastructure.
- pytest, Playwright, Selenium, and other extra dependencies.
- Session notes, supersets, and plate calculators. **[PRD decision: not added]**

**Known limitations (documented in README):**
- No self-service password recovery; the administrator resets passwords in Django admin.
- Local-only operation, with no public deployment (a possible future enhancement).
- iPhone MOV files (HEVC) may not play in some non-Apple desktop browsers.
- Very old MOV files without an `ftyp` box are rejected.

---

## 15. Decisions Made in This PRD (approved)

These settle details the approved materials left open. The user approved all of them on December 3, 2026, with changes to items 7, 10, and 13 (shown as approved).

| # | Decision | Why |
|---|---|---|
| 1 | **Library sorting:** Name A–Z (default) or Z–A. **Pagination:** 25 per page | Meets the sorting/pagination requirement without adding features |
| 2 | **History:** Newest/Oldest sort, filter by exercise (uses the many-to-many relationship), 20 per page | Same requirement; makes the many-to-many relationship visibly useful |
| 3 | RPE 1–10 in 0.5 steps; reps 1–100; template sets 1–20; weight up to 9,999.99 | Sensible bounds matching the prototype |
| 4 | Muscle group and equipment lists as in the prototype | Already reviewed visually |
| 5 | Built-in exercises loaded by a data migration | Always present, including in tests |
| 6 | Demo data via a management command (demo account, no videos) | Lets reviewers try the app immediately; no new dependency |
| 7 | **Changed by the user:** empty workouts default to "Workout", and users can rename any workout | User request |
| 8 | Invalid autosave values are rejected (inline error) and the last valid value is kept, instead of the prototype's auto-uncheck | Simpler and never silently changes the set's checked state |
| 9 | Finishing an active workout deletes unchecked sets, their videos, and empty exercises, after a confirmation that warns about it | Keeps history clean; matches the prototype's finish message |
| 10 | **Changed by the user:** any individual set can be removed (✕ in Edit layout mode), with confirmation if it is checked, has values, or has a video; an exercise keeps at least one set | User request; the ✕ appears only in Edit layout mode to keep rows uncluttered |
| 11 | Exercise detail shows the date each record was set | Data is already available; no extra UI |
| 12 | Time zone set to the local time zone (America/Chicago) with time-zone support on | Dates and times display correctly for the owner |
| 13 | **Changed by the user:** editing a completed workout uses an explicit Save Changes; nothing (including videos) is removed before it, and Cancel deletes nothing. Edit mode therefore does not autosave | User request |
| 14 | **Changed by the user after Phase 9 manual verification (December 4, 2026):** templates on the Workout tab follow the user's own order, set with Move up / Move down in each card's ⋯ menu (no drag-and-drop), instead of name order. Existing templates keep their previous (name) order; new templates go last; the demo templates are ordered Push, Pull, Legs | User request; consistent with the up/down reordering used elsewhere |

## 16. Definition of Done

**For each implementation phase:**
- Its user stories meet their acceptance criteria.
- Automated tests for its behavior pass.
- Ruff lint and format pass.
- Manual browser verification is recorded in `docs/verification/` with actual results.
- Significant corrections are documented.
- `PROMPTS.md` is updated.
- The phase is committed and pushed with a clean working tree.

**For the project:**
- All user stories in Section 5 meet their acceptance criteria.
- The full test suite and Ruff pass on a fresh clone.
- README setup instructions work from a fresh clone: install with uv, migrate, load demo data, run, open on a phone.
- The README documents the known limitations.
- Both relationship types, validated CRUD, search/sort/filter/pagination, file uploads, HTMX interactions, and tested business logic are present and exercised by tests.
- The UI matches the approved Option A prototype in the dark theme, with no horizontal scrolling at 360 px.
- No dependencies beyond those listed in Section 7.
- The public GitHub repository contains the application, documentation (design decisions, research, prototypes, PRD, plan, verification records, `PROMPTS.md`), and tests.

## 17. Further Notes

- The phased implementation plan (`/prd-to-plan`) comes after this PRD is approved. The custom user model must be in the first phase, before any migration.
- The prototypes are throwaway references. Production templates are built fresh with Django templates, vendored Bootstrap, and htmx, following the Option A look.
