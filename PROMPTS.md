# StrengthTrack - AI Engineering Log

## Project Overview

StrengthTrack is a personal strength training application designed to help users record workouts, track progressive overload, review personal records, and upload lifting videos.

## Session Log Format

Each session entry uses the following structure:

- **Session number and title**
- **Date**
- **Prompts Used**
- **Work Completed**
- **Decisions**
- **Verification Results** (when applicable)
- **Corrections and Changes** (when applicable)
- **Next Steps**

Entries record only work that was actually completed and results that were actually observed.

## AI Session Log

### Session 1: Project Setup

**Date:** December 3, 2026

**AI Tools:** ChatGPT (project setup guidance); Claude Code (updating this log)

#### Prompts Used

- ChatGPT: Requests for guidance on setting up the StrengthTrack project (new folder, Git, uv, Django, Ruff, `.gitignore`, documentation folders, `PROMPTS.md`, and the GitHub repository). The exact prompt text was not recorded.
- Claude Code: "Update PROMPTS.md with Session 1: Project Setup, dated December 3, 2026." The prompt listed the completed setup work, defined the session log structure for future entries, and instructed that verification results and work not be invented and that application implementation not begin yet.

#### Work Completed

- Submitted the StrengthTrack proposal and received a grade of 100%.
- Created a new `strengthtrack` project folder.
- Initialized Git and uv.
- Installed Django (runtime dependency) and Ruff (dev dependency group).
- Created `.gitignore` and the documentation folders under `docs/` (`plans/`, `prototypes/`, `research/`, `verification/`).
- Created `PROMPTS.md`.
- Created a public GitHub repository (`TrentWesley/strengthtrack`) and pushed the initial commit.
- Copied seven Claude Code skills from Project #2: Building With APIs into `.claude/skills/`: `grill-me`, `implement`, `prd-to-plan`, `prototype`, `research`, `tdd`, and `to-prd`.

#### Decisions

- Use uv to manage the Python environment and dependencies.
- Use Django as the web framework and Ruff for linting and formatting.
- Keep project documentation in `docs/`, organized into plans, prototypes, research, and verification.
- Reuse the Claude Code engineering workflow skills from Project #2 rather than writing new ones.
- Maintain `PROMPTS.md` as the AI engineering log, using the session format defined above.
- Do not begin implementing the application until planning is complete.

#### Verification Results

Checked in the repository while updating this log:

- `git log` shows two commits on `main`: "Initialize StrengthTrack project and documentation structure" and "Add Claude Code engineering workflow skills".
- `git status` reports `main` is in sync with `origin/main` (`https://github.com/TrentWesley/strengthtrack.git`).
- `pyproject.toml` lists `django>=6.1.4` as a dependency and `ruff>=0.17.6` in the `dev` dependency group.
- `.claude/skills/` contains the seven skill folders listed above.

#### Next Steps

- Plan the application (for example, write a PRD and break it into an implementation plan) before writing any application code.

---

### Session 2: StrengthTrack Design Interview

**Date:** December 3, 2026

**AI Tool:** Claude Code (`/grill-me` skill)

#### Prompts Used

- Before the interview: "Yes, commit the update to PROMPTS.md and push it to GitHub. Verify that the working tree is clean afterward. Do not begin implementing the application yet."
- Interview start:

  > /grill-me
  >
  > I want to build a strength training application called StrengthTrack. I have been involved in strength training for over six years, and I want to create an application that I would personally enjoy using at the gym.
  >
  > I want users to be able to create and name their own workouts, select exercises, and record their sets, reps, weight, and RPE. I want users to be able to see what they did the previous time they performed an exercise so they can track progressive overload.
  >
  > I also want users to be able to upload videos of their lifts and attach them to specific sets so they can review their form and technique.
  >
  > Users should have their own private accounts, be able to review their workout history, create custom exercises, and track personal records.
  >
  > I want the application to look professional and be easy to use on a phone while working out.
  >
  > Ask me one question at a time, provide options, explain your recommendation, and wait for my approval before moving to the next question. Do not begin implementation yet.

- For each of the 14 questions, an approval prompt choosing an option and adding specific requirements or exclusions (recorded under Decisions below).
- Simplicity directive, given before answering Question 8:

  > Before continuing, I want to emphasize that simplicity is a major priority for StrengthTrack. [...] For all remaining design decisions, favor the simplest practical solution that meets the application's core purpose. Avoid overengineering and unnecessary scope expansion. If a feature adds significant complexity without providing meaningful value, recommend leaving it out. Keep the remaining grill-me questions focused on essential decisions.

- Closing prompt: conclude the interview, save the approved design decisions to `docs/plans/strengthtrack-design-decisions.md`, update `PROMPTS.md` with this session, and do not begin implementation or generate the PRD. Wait for approval before proceeding to research.

#### Work Completed

- Committed and pushed the Session 1 `PROMPTS.md` update (commit `bcdf0f0`). `git status` afterward showed a clean working tree, in sync with `origin/main`.
- Conducted a 14-question `/grill-me` design interview, one question at a time, with options and a recommendation for each.
- Saved all approved decisions to `docs/plans/strengthtrack-design-decisions.md`.
- Updated `PROMPTS.md` with this session.

#### Decisions

Full details are in `docs/plans/strengthtrack-design-decisions.md`. Summary of the 14 questions:

1. **What is a "workout"?** Option B: reusable templates plus logged sessions. Sessions and templates do not change each other. Previous performance is looked up per exercise across all templates.
2. **How detailed is a template?** Option B: each exercise has a set count, a rep target (a single number or a range), and an optional target RPE (a single value or a range). Starting a session generates set rows. Sets can be added or removed without changing the template. No prescribed weights, percentages, or progression rules.
3. **What does previous performance show?** Option C: per-row matching to the most recent completed session, the previous session date in the exercise header, and a history panel with the last five sessions and PRs. Only completed sets count. A dash appears when there is no previous data.
4. **When is a set completed?** Option B: a manual checkmark. Weight (≥ 0) and reps (positive whole number) must be valid, and RPE is optional. Sets can be unchecked and edited during a workout. No auto-copy or auto-check.
5. **How does a session start and end?** Option A: start from a template or empty, one active session at a time, auto-saved progress, Resume Workout button, explicit Finish (requires at least one completed set) or Discard (confirmed). Completed sessions can be edited or deleted. No expiration or timers.
6. **Where do exercises come from?** Option B: about 75 shared, read-only built-in exercises, plus private custom exercises (name, muscle group, equipment, optional description) with case-insensitively unique names, search, and filters. Custom exercises with history are archived and can be restored.
7. **What counts as a personal record?** Option C: heaviest weight, best weight for each rep count from 1 to 12, most reps, and a labeled estimated 1RM (Epley for 2–10 reps, actual weight for singles). RPE is ignored. Zero-weight sets count only for most reps. The badge shows when a set is checked, and the record becomes official when the session finishes. No graphs.
8. **How are weight units handled?** Option A: pounds only, nonnegative, up to two decimal places, stored exactly as entered. No kilograms or conversion.
9. **How do lift videos work?** Option A: one optional video per set, uploaded during or after a workout, MP4 or MOV up to 100 MB (validated on the server), private to the owner including direct URLs, deleted along with the set or session. No processing or analysis tools.
10. **How do accounts work?** Option A: Django authentication with email and password, unique case-insensitive emails, 30-day login sessions, password change, and account deletion with password confirmation. No email features, social login, or profile extras.
11. **How are pages built?** Option B: Django templates with HTMX and Bootstrap, in one codebase, with minimal custom JavaScript. No PWA, manifest, offline mode, or React.
12. **Where does the app run and store data?** Option A: local only with SQLite, private local video storage served through an ownership-checked view, Django's standard file storage, and README setup instructions with sample data. No cloud or deployment.
13. **What screens and navigation?** Option B: three tabs (Workout, History, Exercises), with templates managed on the Workout tab, account settings behind a header icon, and PRs reached through individual exercises. The active workout layout uses exercise cards and up/down reordering, with no horizontal scrolling on small phones.
14. **How is the app tested?** Option A: Django's test runner, TDD with `/tdd` where appropriate, Ruff checks, manual mobile and HTMX verification recorded in `docs/verification/`. Each phase is completed, tested, verified, committed, and pushed before the next begins.

#### Corrections and Changes

Changes to Claude's original recommendations:

- **Question 7 (personal records):** Claude recommended per-rep-count bests with an optional, labeled estimated 1RM. The user chose Option C (estimated 1RM included as a standard record) and added the following rules: Epley only for 2–10 reps, actual weight for singles, and PRs official only when the session finishes.
- **Question 8 (weight units):** Claude first recommended a per-user lb/kg preference (Option B). After the user's simplicity directive, Claude revised the recommendation to pounds only with 0.5 lb increments. The user approved pounds only but changed the input rule to allow up to two decimal places (for example, 1.25 lb).
- **Question 11 (frontend):** Claude recommended a minimal home-screen manifest. The user rejected it, along with all PWA and offline support, and added Bootstrap for styling.
- **Question 5 (session lifecycle):** Claude proposed asking whether to discard a session with no checked sets. The user made it a requirement that finishing requires at least one completed set.

Other corrections:

- The user's first answer to Question 3 was cut off mid-sentence ("If"). Claude asked for the rest of the sentence before continuing, and the user resent the complete answer, which added the dash rule for missing previous data.

Additions the user made beyond the recommendations are recorded in the Decisions section and the design decisions document.

#### Next Steps

- Wait for the user's approval before proceeding to research.
- Then write the PRD with `/to-prd` and break it into an implementation plan with `/prd-to-plan`.
- Settle the smaller open details listed in the design decisions document (RPE range, range validation, muscle group and equipment lists, built-in exercises, sample data).

---

### Session 3: Technical Research

**Date:** December 3, 2026

**AI Tool:** Claude Code (`/research` skill, run as a background research agent)

#### Prompts Used

- "Yes, commit and push both files to GitHub. Verify that the working tree is clean afterward. I approve the completed design decisions. We are ready to move on to research. Do not begin implementation yet."
- Claude proposed four research topics (private video playback, email-based accounts, htmx with Django, Bootstrap 5). The user approved them and added two more:

  > 5. Django database relationships for workout templates, workout sessions, exercises, and sets. Research how to implement one-to-many and many-to-many relationships while preserving independence between templates and completed sessions.
  >
  > 6. Efficient previous-performance lookups and personal record calculations using Django's ORM.
  >
  > Keep the research focused and practical. Use official documentation and reliable technical sources.
  >
  > For each topic, document: Research question, Source links, Key findings, Recommended approach, Design decisions supported by the research.
  >
  > Prioritize simplicity and avoid unnecessary dependencies.
  >
  > Save the findings to docs/research/strengthtrack-research.md and update PROMPTS.md with Session 3: Technical Research.
  >
  > Do not begin implementation, prototyping, or PRD creation yet. Wait for my review.

- Review prompt: the user approved the research findings with eight decisions (recorded under Decisions below), plus this correction:

  > One important correction: the application must demonstrate both one-to-many and many-to-many database relationships. Use Django ManyToManyField relationships with explicit intermediary models for workout templates and exercises, and workout sessions and exercises. Preserve the position fields and other approved design requirements.

  The prompt also asked Claude to update the research document, the design decisions, and `PROMPTS.md`, to remove a duplicated Corrections and Changes heading in Session 3, to commit and push, and stated that the next stage is `/prototype`, not `/to-prd`, after the user's approval.

#### Work Completed

- Committed and pushed the design decisions document and the Session 2 log (commit `27587ee`). `git status` afterward showed a clean working tree, in sync with `origin/main`.
- A background research agent investigated all six topics using official documentation, the Django 6.1.4 source installed in `.venv`, and standards documents. It wrote the findings to `docs/research/strengthtrack-research.md`, with the requested five subsections per topic, a Summary of Recommendations, Open Questions, and Items Not Verified.
- Research was checked against Django 6.1 (installed 6.1.4), htmx 2.0.11, and Bootstrap 5.3.9.
- After the user's review, updated the research document (topic 5 model sketch, topic 6 PR badge rules, resolved open questions) and the design decisions document with the decisions below.

#### Key Findings

1. **Private video playback:** Django 6.1 does not support HTTP Range requests (206 Partial Content), and iOS requires them for video playback. A small custom view helper is needed. Default upload settings already stream large files to disk, and the 100 MB limit must be enforced in form validation. Django does not delete files when rows are deleted, so cleanup uses a `post_delete` signal.
2. **Accounts:** a custom user model with email as the login field, created before the first migration. Emails are lowercased on input. Logout is POST-only. A 30-day session cookie age.
3. **htmx:** htmx 2.0.11, vendored in `static/`, with CSRF passed through `hx-headers`. django-htmx is not needed. Django 6.0+ template partials. A config line lets 422 validation responses display.
4. **Bootstrap:** 5.3.9, vendored (the phone may have no internet at the gym when the app is served from a laptop). `inputmode` attributes for phone keyboards. A compact grid set row for 360px screens.
5. **Models:** the research originally recommended plain foreign-key row models rather than many-to-many (superseded; see Corrections and Changes). Ranges stored as min/max fields with check constraints. `RESTRICT` rather than `PROTECT` for exercise references, because `PROTECT` would block account deletion. A partial unique constraint for one active session. Copy-on-start inside a transaction.
6. **Queries and PRs:** previous performance via `Subquery`/`OuterRef` in a few queries. PRs computed in Python using `Decimal`. SQLite integer division would break an ORM-based Epley calculation.

**Recommended dependencies:** none beyond Django. htmx and Bootstrap are vendored static files.

#### Decisions

The user approved the research findings and resolved its eight open questions:

1. Use htmx 2.0.11.
2. The maximum video size is 100 × 1024 × 1024 bytes (104,857,600 bytes).
3. Reject unsupported older MOV files with a clear validation message.
4. Use a fixed 30-day login duration.
5. Previous performance comes from the most recent completed session containing at least one checked set of that exercise. Duplicate exercises within the same template or session are not allowed.
6. The first qualifying set establishes a PR. Later PR badges require beating both the official record and earlier qualifying sets in the active session. Records become official only when the workout is finished.
7. Archived exercises preserve workout history. Templates containing archived exercises must have those exercises removed or replaced before starting.
8. Previous performance uses a compact format such as `225 × 5 @8`, omitting RPE when it was not recorded.

Two minor questions remain for the prototype or PRD: whether deleting a custom exercise with no history also removes it from templates, and whether "earlier qualifying sets" means a lower set number or the order in which sets were checked.

#### Verification Results

- Claude spot-checked three findings against the installed Django 6.1.4 source: `django/http/response.py` contains no Range handling; `CheckConstraint` takes a `condition` argument; and `PROTECT` and `RESTRICT` are separate handlers in `django/db/models/deletion.py`. All three match the research.
- The research agent marked these items as not verified: a current (post-2016) Apple source for the byte-range requirement; that all iPhone recordings begin with an `ftyp` box; iOS Safari zooming on small-font inputs; htmx 2's handling of out-of-band elements in unswapped error responses; and HEVC MOV playback in non-Apple browsers.

#### Corrections and Changes

- The research prompt suggested `PROTECT` to support archiving exercises. The research found that `PROTECT` would block account deletion, and recommends `RESTRICT` instead.
- **Many-to-many relationships (user correction):** the research recommended plain foreign-key row models and no `ManyToManyField`. The user corrected this because the application must demonstrate both one-to-many and many-to-many relationships. Templates ↔ exercises and sessions ↔ exercises now use `ManyToManyField` with explicit intermediary models (`TemplateExercise`, `SessionExercise`), keeping the `position` fields. The research model sketch was updated: the session's row relation was renamed to `items` to avoid clashing with the new `exercises` many-to-many field, and unique constraints were added to prevent duplicate exercises.
- **Duplicated heading:** the user asked Claude to remove a duplicated Corrections and Changes heading in Session 3. Claude checked `PROMPTS.md` and found only one such heading in Session 3; the other is Session 2's own heading. No heading was removed.
- **Next stage:** Claude's earlier next step was the PRD (`/to-prd`). The user changed the next stage to `/prototype`.

#### Next Steps

- Wait for the user's approval, then begin the prototype stage (`/prototype`).
- Do not begin implementation or the PRD.
