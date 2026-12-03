# CLAUDE.md — StrengthTrack

Engineering guidelines for working in this repository. The approved requirements live in the documents below; read the relevant parts before each phase and **do not duplicate or contradict them**.

| Document | Role |
|---|---|
| `docs/plans/strengthtrack-prd.md` | **Approved PRD: the source of truth** for scope, user stories, acceptance criteria, models, rules, and the definition of done |
| `docs/plans/strengthtrack-design-decisions.md` | Approved design decisions and the Option A UI conventions |
| `docs/research/strengthtrack-research.md` | Technical research: Django 6.1, htmx, Bootstrap, model, and query guidance |
| `docs/prototypes/index.html` (variant A) | Visual reference for the approved UI. Throwaway code; never copy it into the app |
| `docs/plans/` (phased plan, once created) | The phase being implemented |
| `PROMPTS.md` | AI engineering log, updated every session |

## Purpose and Scope

StrengthTrack is a private, mobile-first, dark-themed web app for logging strength training:

- reusable templates and workout sessions;
- per-set previous performance and personal records;
- private lift videos attached to sets;
- workout history and an exercise library.

**Build exactly what the PRD specifies.** If something seems missing or wrong, ask; don't add it. The out-of-scope list in PRD Section 14 is binding.

## Simplicity Rules

- Choose the simplest solution that meets the acceptance criteria. No speculative abstractions, base classes, settings flags, or "future-proofing".
- **No new dependencies.**
  - Python: Django only, with Ruff as the dev tool.
  - Frontend: vendored htmx 2.0.11 and Bootstrap 5.3.9 (CSS and the JS bundle) only.
  - Anything else needs the user's explicit approval first.
- No features, screens, settings, statistics, or graphs beyond the PRD.
- No React, build tools, PWA, CDN assets at runtime, cloud services, or PostgreSQL.

## Technology Stack

- Python 3.14, Django 6.1, SQLite, managed with **uv** (`uv add`, `uv run`). Never use pip directly.
- Django templates with **htmx 2.0.11** and Django's built-in template partials. No django-htmx.
- **Bootstrap 5.3.9**, vendored under `static/vendor/` with its license. Check the SHA-384 against the hashes in the research doc.
- Time zone `America/Chicago`, with `USE_TZ = True`.

## Project Structure

```
config/          Django project (settings, root urls, wsgi/asgi)
accounts/        Custom User (email login), registration, password change, account deletion
training/        Exercises, templates, sessions, sets, records, history, videos
  services.py      Business rules: start/finish/save-changes, previous performance, records, badges, delete-or-archive
  tests/           Tests split by area (test_records.py, test_sessions.py, ...)
templates/       Base layout, partials, per-app templates
static/          Project CSS and vendor/ (htmx, Bootstrap)
private_media/   Uploaded videos: git-ignored and never routed
docs/            Plans, research, prototypes, verification records
```

- The **custom User model and `AUTH_USER_MODEL` must exist before the first migration** (phase 1).
- Add `private_media/` to `.gitignore` when it is introduced.
- Read secrets and debug settings from environment variables, with safe local defaults. Never commit secrets or `db.sqlite3`.

## Coding Standards

- **PEP 8 via Ruff.** Readable, explicit code; short functions; comments only where the *why* is not obvious.
- **Naming:**
  - Models: singular PascalCase (`WorkoutSession`, `SessionSet`).
  - Fields, functions, and variables: snake_case.
  - URL names: `app:verb-noun` style (`training:session-detail`).
  - Templates: `app/<page>.html`, with partials as named blocks or in `app/partials/`.
  - Tests: `test_<behavior>` describing the rule.
- **Business logic goes in `services.py` functions, not in views or templates.** Views handle HTTP, forms handle input validation, and models and constraints guard integrity.
- Use Django forms for **all** input validation, including htmx endpoints. Return **422** with the re-rendered partial on validation errors.
- Wrap multi-step writes in `transaction.atomic()`. Delete files only in `transaction.on_commit`.
- Avoid N+1 queries (`select_related`, `prefetch_related`, `Subquery`). Compute personal records in Python with `Decimal`, never with SQL division.

## Data Model Requirements (PRD Section 8)

- **One-to-many:**
  - User → templates, sessions, and custom exercises;
  - template → template exercises;
  - session → session exercises;
  - session exercise → sets.
- **Many-to-many with explicit intermediary models:**
  - `WorkoutTemplate.exercises` through `TemplateExercise`;
  - `WorkoutSession.exercises` through `SessionExercise`.
  - Keep `position` on the intermediaries. Ordered display uses the intermediary rows; relationship queries use the many-to-many fields.
- **Exercise foreign keys use `RESTRICT`, never `PROTECT`.** `PROTECT` would block account deletion. Never use `DB_CASCADE`, because it skips video cleanup signals.
- Enforce the PRD constraints in the database:
  - one active session per user;
  - no duplicate exercise per template or session;
  - range checks;
  - a completed set has weight and reps;
  - case-insensitive unique names.
- Use `CheckConstraint(condition=...)`. The `check=` argument was removed in Django 6.0.
- Built-in exercises (about 75) are loaded by a data migration.

## Authentication, Authorization, and Video Privacy (PRD Section 10)

- **Login and accounts:**
  - Email login with emails stored lowercase.
  - Logout is POST only.
  - Fixed 30-day sessions.
  - Account deletion requires the password.
- **Access control:**
  - `LoginRequiredMiddleware`, exempting only login and registration.
  - **Every query is scoped to `request.user`.** Another user's object returns **404**.
  - Built-in exercises are read-only.
- **CSRF:** on every POST. htmx sends the token through `hx-headers` on `<body>`.
- **Videos:**
  - Stored in `private_media/` with UUID filenames and never routed or exposed through `.url`.
  - Served only by an ownership-checked view with HTTP Range (206/416) support.
  - Validated on the server: extension, size ≤ 104,857,600 bytes, and `ftyp` at byte offset 4.
  - Files are deleted on replace, remove, set, session, or account deletion, finish cleanup, and Save Changes. **Never** on Cancel.

## UI Conventions (Approved Option A — Minimalist Cards)

- **Dark theme only.**
  - Near-black page, charcoal header and tab bar, dark grey cards and inputs, white and light-grey text, subtle 1 px borders.
  - No light mode, gradients, decorative graphics, bright colors, or non-essential animation.
- **Color meaning:** **green** only for completed sets and PRs; **red** only for errors and destructive actions. Primary buttons are near-white with dark text.
- **Layout:** cards for exercises, templates, workouts, and library items.
- **Navigation:** three bottom tabs (Workout, History, Exercises) with icons and labels, an account icon in the header, and back arrows on sub-pages.
- **Set row:**
  - Columns: set number · previous (`225 × 5 @8`, "—" if none) · weight · reps · RPE · video · separate ✓.
  - 16 px inputs with `inputmode="decimal"` or `"numeric"`. Never `type="number"`.
- **Panels:**
  - History and records, video, and the exercise picker open as **bottom sheets** (Bootstrap offcanvas).
  - Confirmations use small dialogs.
  - Every destructive action confirms.
- **Modes:**
  - Edit layout mode shows up/down/remove on each exercise and ✕ on each set.
  - Completed-workout edit mode has a sticky Cancel / Save Changes bar and does not autosave.
- **Feedback:** a "Saved" indicator after autosave, and inline errors next to fields.
- **Must work at 360 px with no horizontal scrolling.** Icons are a few inline SVGs; no icon library.

## Testing and TDD

- Use Django's built-in runner: `uv run python manage.py test`. Do not add pytest, Playwright, Selenium, factory libraries, or coverage tools.
- Use the `/tdd` skill for the phase's important behaviors: business rules, validation, authorization, and video privacy. Write the failing test first.
- Every phase's tests cover its acceptance criteria. Always include **cross-user 404 tests** for owned objects and htmx endpoints.
- Tests must be deterministic: no network, temporary media directories, and fixed times where dates matter.

## Linting and Formatting

- Run `uv run ruff check .` and `uv run ruff format --check .`. Both must pass with no warnings before a phase is complete.
- Fix the code rather than silencing rules. Any `noqa` needs a reason comment.

## Phase Workflow (one phase at a time)

1. Implement **only the requested phase** of the approved plan. Do not start the next phase or "get ahead".
2. Run the full test suite and both Ruff checks, and fix every failure.
3. Give the user manual browser verification steps with expected results:
   - device mode at 360/390/430 px;
   - a real phone on the LAN where relevant;
   - the htmx interactions;
   - a two-account privacy check.
4. **Wait for the user to confirm manual verification** before marking the phase complete.
5. Record **actual** results in `docs/verification/phase-<N>.md`: date, environment, the automated test and Ruff output summary, manual steps with pass/fail, and any issues found. Never invent or predict results; mark anything not run as "Not verified".
6. Document significant corrections made after verification: what was wrong, the fix, and how it was re-verified. Record them in the verification file and in `PROMPTS.md`.
7. Commit and push (see Git below), then confirm the working tree is clean.

## PROMPTS.md Maintenance

Add a session entry for every working session, using the format at the top of `PROMPTS.md`:

- session number and title, and date;
- Prompts Used (quote the important prompts);
- Work Completed and Decisions;
- Verification Results and Corrections and Changes, when applicable;
- Next Steps.

Record only work that was actually done and results that were actually observed.

## Git

- Commit and push after each **completed and verified** phase, and when the user asks for documentation commits.
- Use clear, imperative commit messages (for example "Add session logging and previous performance (phase 3)").
- Never commit secrets, `.env`, `db.sqlite3`, `private_media/`, or `.claude/settings.local.json`.
- Never force-push or rewrite history. Never skip hooks.
- Verify the working tree is clean after pushing.
