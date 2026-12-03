# StrengthTrack Design Decisions

Approved through a `/grill-me` design interview on December 3, 2026 (Session 2 in `PROMPTS.md`), and updated with decisions made after reviewing the technical research the same day (Session 3, `docs/research/strengthtrack-research.md`), at the start of UI prototyping (Session 4), and during PRD review (Session 5).

## Guiding Principle: Simplicity

StrengthTrack must be a clean, minimal, mobile-first application that is easy to use between sets at the gym. Users should not feel overwhelmed by excessive features, statistics, buttons, or navigation options.

The core purpose is to:

- Create workouts
- Log sets
- View previous performance
- Review workout history
- Upload lifting videos

For every design decision, favor the simplest practical solution that meets this core purpose. Leave out features that add significant complexity without meaningful value.

## 1. Workouts: Templates and Sessions

- A **template** is a reusable, named workout plan (for example, "Push Day").
- A **session** is one logged occurrence of a workout.
- Users can start a session from a template or start an empty session.
- A session takes a copy of the template's contents when it starts. Changes made during a session do not change the template.
- Editing a template does not change past workout history.
- Previous performance is looked up **per exercise**, regardless of which template the exercise was performed in.
- An exercise can appear **only once** in a template and only once in a session. Duplicates are not allowed.

Data relationships (course requirement: demonstrate both one-to-many and many-to-many relationships):

- **One-to-many:** a user has many templates, sessions, and custom exercises; a session exercise has many sets.
- **Many-to-many:** templates ↔ exercises and sessions ↔ exercises, each using Django's `ManyToManyField` with an explicit intermediary model (`TemplateExercise` and `SessionExercise`). The intermediary models store the exercise's `position` and its targets, and session exercises own their sets.

## 2. Template Contents

Each exercise in a template has:

- A planned set count
- A rep target: a single number (for example, 5) or a range (for example, 10–15)
- An optional target RPE: a single value (for example, 8) or a range (for example, 7–8)

Starting a session from a template automatically generates the planned set rows. Each row displays previous performance alongside the actual weight, reps, and RPE fields.

Users can add or remove sets during a session without modifying the template.

**Excluded:** prescribed weights, percentages, and automatic progression rules. Users decide based on previous performance.

## 3. Previous Performance

- Each set row displays the weight, reps, and RPE of the **corresponding set number** from the most recent **completed session containing at least one checked set of that exercise**, regardless of template.
- Previous performance uses a compact format such as `225 × 5 @8`. The RPE part is omitted when RPE was not recorded.
- The exercise header displays the date of that previous session.
- An exercise history panel shows the last five completed sessions for the exercise and its personal records. Opening it never loses current workout progress.
- Only completed (checked) sets count. Skipped sets, blank rows, and unfinished sessions do not count.
- If there is no corresponding previous set or no exercise history, display a dash (—).

## 4. Completing Sets

- Each set has a checkmark the user selects manually after completing the set.
- A set can be checked only when weight and reps are valid:
  - Weight: zero or greater
  - Reps: a positive whole number
  - RPE: optional
- Completed sets are visually distinguished from incomplete sets.
- During an active workout, users can uncheck and edit sets to correct mistakes.
- Unchecked sets do not count toward previous performance or personal records, even if their fields contain values.

**Excluded:** automatically copying previous performance into set fields, and automatically marking sets as completed.

## 5. Session Lifecycle

- Users can start a session from a template or create an empty session.
- Users can have only **one active session** at a time.
- Workout progress in an active session saves automatically, so users can close the application and resume later.
- The home screen displays a Resume Workout button when a session is active.
- Users must explicitly **finish** or **discard** a session.
  - Finishing requires at least one completed set.
  - Discarding requires confirmation.
- Completed sessions can be edited or deleted from workout history. Deleting requires confirmation.
- Empty sessions are named "Workout" by default. Users can rename any session.
- Users can add sets and remove **any individual set** (not just the last). Removal uses a small ✕ shown in the workout's Edit layout mode, and asks for confirmation if the set is checked, has values, or has a video.
- Finishing an active session removes unchecked sets (and their videos) after a confirmation that warns about it.
- Editing a **completed** session does not autosave. Changes, including removing sets, exercises, or videos, are applied only when the user taps **Save Changes**. **Cancel** discards pending changes and never deletes existing data.
- Personal records and previous performance automatically reflect changes to completed sessions.

**Excluded:** automatic session expiration and background timers.

## 6. Exercise Library

- Approximately **75 built-in exercises**, shared by all users and read-only.
- Users can create **private custom exercises** with:
  - Exercise name
  - Muscle group
  - Equipment type
  - Optional description
- Exercise names are case-insensitively unique among the exercises available to that user (built-in plus their own custom exercises).
- Users can search exercises by name and filter by muscle group and equipment type.
- Custom exercises are editable.
- A custom exercise can be **permanently deleted only if it is not referenced by any workout history or template**. Otherwise it is **archived**, preserving history and personal records. Archived exercises are hidden from exercise pickers and can be restored.
- A template containing an archived exercise cannot be started until that exercise is removed or replaced. The app shows a clear message naming the archived exercise.

## 7. Personal Records

Personal records per exercise:

- Heaviest weight lifted
- Heaviest weight for each exact rep count from 1 to 12
- Most reps completed in a single set
- Estimated 1RM, clearly labeled as an estimate

Estimated 1RM rules:

- Single-rep sets use the actual weight.
- Sets of 2–10 reps use the Epley formula: `weight × (1 + reps / 30)`.
- Sets above 10 reps do not produce an estimate.

Other rules:

- RPE does not affect personal records.
- Zero-weight sets count toward the most-reps record but not toward weight-based records.
- A new record must **exceed** the previous record. A tie is not a new record.
- A new-PR badge appears when a user completes a set that exceeds their previous record. The record becomes official only when the session is finished.
- The first qualifying set for a record establishes a PR.
- Within an active session, later badges require beating both the official record and earlier qualifying sets in that session. "Earlier" means **the order in which sets were checked**, not set number.
- Provisional badges are recalculated whenever a set is edited or unchecked.
- Personal records are calculated from completed sets in completed sessions and automatically reflect edits or deletions to workout history.
- Personal records are accessed through individual exercises, not a separate navigation tab.

**Excluded:** advanced analytics and graphs. Keep the personal records interface simple.

## 8. Weight Units

- **Pounds only.**
- Weights are nonnegative, with up to two decimal places (for example, 1.25 lb and 2.5 lb).
- Weights are stored exactly as entered.
- Zero is allowed for bodyweight exercises.

**Excluded:** kilogram support, unit conversions, and unit preferences.

## 9. Lift Videos

- One optional video per set.
- Videos can be uploaded during an active session or afterward through workout history.
- Supported formats: MP4 and MOV. Maximum size: 100 MB, defined as 100 × 1024 × 1024 bytes (104,857,600 bytes). File type and size are validated on the server.
- Older or unusual MOV files that fail the format check are rejected with a clear validation message.
- Users can play, replace, and remove their videos.
- Videos are private and accessible only to their owner, including through direct URLs.
- Video files are deleted when their set or session is deleted.
- Each set has a small video attachment button. Playback uses the browser's built-in video player.

**Excluded:** video compression, conversion, thumbnails, custom recording tools, and advanced video analysis.

## 10. Accounts

- Users register and log in with an email address and password.
- Email addresses are unique and case-insensitive.
- Use Django's authentication system, password hashing, and password validators.
- Users stay logged in for a **fixed** 30 days from login (not extended by each visit) unless they log out manually.
- Account settings allow users to change their password or delete their account.
- Account deletion requires password confirmation and removes all associated user data and videos.
- Users can access only their own workouts, templates, custom exercises, personal records, and videos.

**Excluded:** email verification, password recovery emails, social login, usernames, profile pictures, and unnecessary profile settings.

## 11. Frontend Architecture

- Django templates with **HTMX 2.0.11**, in one Django codebase.
- **Bootstrap** for styling and responsive layouts.
- The interface is clean, minimal, professional, and mobile-first.
- HTMX handles automatic saving, completing sets, adding and removing sets, exercise searching, and viewing exercise history without unnecessary page reloads.
- Provide clear feedback when changes are saved and when validation errors occur.
- Keep custom JavaScript to a minimum.

**Excluded:** PWA support, a home-screen manifest, offline functionality, React, and a separate frontend.

## 12. Database, Storage, and Hosting

- **SQLite** database.
- Videos are stored locally in a private media directory.
- Videos are served through an authenticated Django view that verifies ownership.
- The database, uploaded videos, and sensitive configuration are excluded from Git.
- Use Django's standard file-storage system so future deployment remains possible.
- `README.md` provides clear local setup instructions and sample data.

**Excluded:** cloud hosting, cloud storage, PostgreSQL, and deployment infrastructure.

## 13. Screens and Navigation

Three primary navigation tabs:

- **Workout:** lists templates, each with Start and a small menu for Edit and Delete, plus New Template and Empty Workout actions. When a session is active, the Workout tab opens directly into that session.
- **History:** completed sessions, newest first. Sessions can be viewed, edited, deleted, and given videos.
- **Exercises:** the exercise library with search and filters. Each exercise shows its history and personal records.

Account settings are reached through a small icon in the header.

Active workout screen:

- **Header:** session name, Finish button, and Discard in a menu.
- **One card per exercise:** exercise name, previous session date, a history button, and set rows showing set number, previous performance, weight, reps, RPE, video button, and checkmark.
- **Card footer:** Add Set button.
- **Bottom of the page:** Add Exercise button (opens exercise search).
- Exercises can be removed and reordered within the session.
- The screen must remain readable on smaller phones without horizontal scrolling.

Exercises are reordered with simple **up and down buttons** in both templates and active sessions (in the workout's Edit layout mode).

**Excluded:** drag-and-drop.

## Approved UI Design: Option A, Minimalist Cards

Selected by the user on December 3, 2026, after comparing two prototypes (Session 4). Both prototypes are kept in `docs/prototypes/` (`index.html`) as evidence of the comparison.

Option A conventions:

- **Theme:** dark only. Black and charcoal grey backgrounds, dark grey cards and input fields, white and light grey text, subtle borders, and clean system typography. Green is used only for completed sets and personal records; red only for errors and destructive actions. No gradients, unnecessary graphics, excessive animations, or bright colors.
- **Layout:** one card per exercise (and per template, workout, and library item), with comfortable spacing.
- **Set rows:** large inputs (16px text) for weight, reps, and RPE, the previous-performance column, a small video button, and a **separate checkmark button** on each set. Completed rows are tinted green; new PRs show a small green label under the row.
- **Panels:** exercise history and records, video attachments, and the exercise picker open as **slide-up bottom sheets** over the current screen, so the workout stays in view. Confirmations use a small centered dialog.
- **Navigation:** three bottom tabs with an icon and a label (Workout, History, Exercises), and an account icon in the header.
- **Primary buttons:** light (near-white) buttons with dark text. Destructive actions use red text or a red outline.

User's reasons for choosing Option A:

- The card-based layout is clean and organized.
- Larger inputs make logging workouts easier on a phone.
- Separate completion checkmarks make tracking sets more intuitive.
- The black and charcoal grey theme matches the preferred appearance.
- Slide-up panels give access to information without leaving the workout.
- The interface feels professional without being overwhelming.

Option B (compact training log) was not selected.

## 14. Testing and Verification

- Use Django's built-in test runner (`manage.py test`).
- Follow test-driven development using the `/tdd` skill where appropriate.
- Test core business logic, validation, authentication, authorization, and video privacy.
- Run Ruff linting and formatting checks.
- Perform manual browser verification, including mobile layouts and HTMX interactions.
- Record actual verification results in `docs/verification/`.

Development process:

- Complete, test, and manually verify each implementation phase before starting the next phase.
- Commit and push each completed phase.
- Document significant corrections made after manual verification.

**Excluded:** pytest, Playwright, Selenium, and other unnecessary testing dependencies.

## Known Limitations

- No self-service password recovery. A forgotten password must be reset by an administrator through the Django admin.
- Local-only operation. The application is not publicly deployed.

## Potential Future Enhancements

- Public deployment.

## Details Settled in the PRD

The smaller details previously listed here (RPE range, range validation, muscle group and equipment lists, built-in exercises, sample data), plus sorting, pagination, validation bounds, and the time zone (America/Chicago), are settled in the approved `docs/plans/strengthtrack-prd.md` (Section 15).
