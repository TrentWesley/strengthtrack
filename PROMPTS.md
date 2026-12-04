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

---

### Session 4: UI Prototyping

**Date:** December 3, 2026

**AI Tool:** Claude Code (`/prototype` skill, UI branch)

#### Prompts Used

- Prototype request (first sent as pasted text beginning with `/prototype`):

  > I approve moving forward with prototyping.
  >
  > For the two remaining questions:
  > - Allow permanent deletion of custom exercises only if they are not referenced by workout history or templates. Otherwise, archive them.
  > - Evaluate provisional PR badges based on the order in which sets are checked. Recalculate them when sets are edited or unchecked.
  >
  > Review the approved design decisions and technical research before creating the prototype.
  >
  > I want StrengthTrack to have a very simple, professional, minimalist dark theme. [Design preferences: black and charcoal backgrounds; dark grey cards and inputs; white and light grey text; green for completed sets and PRs; red only for errors and destructive actions; clean typography and subtle borders; no gradients, unnecessary graphics, excessive animations, or bright colors; dark theme only; mobile-first with no horizontal scrolling.]
  >
  > Create two simple UI variations for comparison: Option A: Minimalist card-based layout. Option B: Compact training-log layout.
  >
  > Include representative screens for: login and registration; workout home and template management; active workout logging; workout history; exercise library and custom exercises; previous performance and personal records; video attachments.
  >
  > Use realistic strength training sample data. Save the browser-viewable prototypes in docs/prototypes/ with an index.html page that allows me to compare both options. Keep the prototypes lightweight and do not build the Django backend yet. [...] Update PROMPTS.md with Session 4: UI Prototyping. Do not generate the PRD or begin application implementation until I approve a prototype.

- The user then typed `/prototype` directly to start the skill.
- Selection prompt:

  > I reviewed both prototypes and selected Option A: Minimalist cards. [...] Use Option A as the approved design for StrengthTrack. Preserve both prototypes in docs/prototypes/ as evidence of the design comparison. Document my selection and reasoning in the design decisions document and Session 4 of PROMPTS.md. Commit and push all prototype files and updated documentation to GitHub. Verify that the working tree is clean. Wait for my approval before beginning the PRD. Do not begin application implementation.

#### Work Completed

- Recorded the two decisions above in `docs/plans/strengthtrack-design-decisions.md` and `docs/research/strengthtrack-research.md`.
- Reviewed the design decisions and the research (including the Bootstrap set-row guidance) before building.
- Built a standalone, throwaway UI prototype in `docs/prototypes/`:
  - `index.html`: comparison page with a variant switcher (buttons and ←/→ keys, remembered on reload), a "jump to screen" menu covering all requested screens, a phone-width selector (360, 390, 430 px), a sample-data reset, and a live state readout.
  - `data.js`: realistic in-memory sample data (Push/Pull/Leg templates, eight finished workouts from November 3–30, 2026, built-in and custom exercises including an archived one, sample videos) plus the approved rules: previous performance, personal records, provisional PR badges in check order, validation, and delete-or-archive.
  - `variant-a.js`: **Option A, minimalist cards.** Spacious cards per exercise, a separate checkmark button per set, icon and label bottom tabs, and bottom sheets for history, video, and the exercise picker.
  - `variant-b.js`: **Option B, compact training log.** Full-width logbook rows with hairline dividers, sticky exercise headers, the set number doubles as the completion toggle, text-only tabs, and full-screen pages with a Back link for panels.
  - `prototype.css`: shared dark-theme tokens plus separate layout rules per variant.
- The prototype uses Bootstrap 5.3.9 CSS from the CDN (with the official integrity hash) for convenience only. There is no Django backend, nothing is saved, and reloading resets the data.
- After the user selected Option A, recorded the selection, its conventions, and the user's reasons in the design decisions document and this log, and committed and pushed the prototypes and documentation.

#### Decisions

- A custom exercise can be permanently deleted only if it is not referenced by any workout history or template. Otherwise it is archived. (`TemplateExercise.exercise` now uses `RESTRICT` in the research sketch.)
- Provisional PR badges are evaluated in the order sets are checked, and are recalculated when sets are edited or unchecked.
- **Approved UI design: Option A, Minimalist cards.** The user selected it after reviewing both prototypes, for these reasons:
  - The card-based layout is clean and organized.
  - Larger inputs make logging workouts easier on a phone.
  - Separate completion checkmarks make tracking sets more intuitive.
  - The black and charcoal grey theme matches the preferred appearance.
  - Slide-up panels give access to information without leaving the workout.
  - The interface feels professional without being overwhelming.
- Both prototypes are preserved in `docs/prototypes/` as evidence of the comparison. The Option A conventions are recorded in `docs/plans/strengthtrack-design-decisions.md` under "Approved UI Design".

#### Verification Results

- Confirmed the Bootstrap 5.3.9 CSS on the CDN matches the integrity hash in the research document (`sha384-yEPZ7jP9...`).
- Ran a test page in headless Chrome that loads the prototype files:
  - Rendered all 14 jump-menu screens in both variants (28 renders) at 360 px width. No script errors, no elements extending past the phone frame, and no horizontal scrolling.
  - Rule checks matched the approved design: official Bench Press records computed from history (heaviest 255, estimated 1RM 270 from 225 × 6, most reps 6); previous performance taken from Nov 30 and matched by set number; invalid weight, reps, and RPE rejected; check order respected (240 × 5 checked before 235 × 5 earns the badge, and 235 × 5 does not); finishing made the new 5RM official; starting a template with an archived exercise was blocked with a message.
- Reviewed screenshots of eight screens across both variants. After review, fixed two Option B issues: rep-best labels now read "1RM" to "12RM", and logged sets no longer break across lines.
- Not verified: behavior on a real phone (including the reported iOS zoom on small inputs), and playback of real iPhone MOV files in desktop browsers.

#### Corrections and Changes

- The first `/prototype` request was sent as pasted text, so the skill did not start. The skill can only be started by the user, so Claude asked the user to type `/prototype` directly.
- Fixed the two Option B display issues found during screenshot review (see Verification Results).

#### Next Steps

- Wait for the user's approval before beginning the PRD (`/to-prd`).
- Do not begin application implementation.

---

### Session 5: Product Requirements Document

**Date:** December 3, 2026

**AI Tool:** Claude Code (`/to-prd` skill)

#### Prompts Used

- `/to-prd` with these instructions:

  > Create the Product Requirements Document for StrengthTrack using the following approved materials: docs/plans/strengthtrack-design-decisions.md, docs/research/strengthtrack-research.md, docs/prototypes/ (approved Option A: Minimalist Cards), PROMPTS.md
  >
  > The PRD should include: Project overview and objectives; Target users; Functional requirements; Nonfunctional requirements; User stories and acceptance criteria; Database models and relationships; Business logic and validation rules; Authentication, authorization, and video privacy; Approved UI design; Testing and verification requirements; Scope exclusions and known limitations; Definition of done
  >
  > Ensure the application includes: One-to-many and many-to-many database relationships; Validated CRUD operations; Search, sorting, filtering, and pagination; Tested business logic beyond basic CRUD; File uploads and HTMX interactions; Automated tests and manual browser verification
  >
  > Resolve the remaining minor design details by recommending the simplest practical solutions. Ask for my approval if any decision significantly changes the approved scope. [...] Save the PRD to docs/plans/strengthtrack-prd.md. Update PROMPTS.md with Session 5: Product Requirements Document. Do not begin implementation or create the phased implementation plan yet. Wait for my review and approval.

- Approval prompt:

  > I approve the PRD and the remaining design decisions with three small changes:
  >
  > 1. Empty workouts should default to "Workout" but allow users to rename them.
  > 2. Users should be able to remove individual sets, not just the last set. Keep the removal control simple and require confirmation if the set contains completed data or a video.
  > 3. Finishing an active workout may remove unchecked sets after confirmation. However, editing a completed workout must require an explicit Save Changes action before permanently removing any data or videos. Canceling edits must not delete existing data.
  >
  > All other proposed decisions are approved, including the America/Chicago time zone. Update the PRD, design decisions document, and PROMPTS.md to reflect these changes. Mark the PRD as approved, commit and push the documentation to GitHub, and verify that the working tree is clean. Do not begin implementation yet. Wait for my approval before creating CLAUDE.md and the phased implementation plan.

#### Work Completed

- Wrote `docs/plans/strengthtrack-prd.md` from the approved design decisions, research, Option A prototype, and earlier sessions. It covers every section requested, including:
  - 47 user stories with acceptance criteria;
  - a model and relationship table;
  - validation and business rules;
  - an HTMX interaction table;
  - the Option A UI specification;
  - testing requirements;
  - a definition of done.
- The skill's default location (`prd/`) was replaced by the user's requested path, `docs/plans/strengthtrack-prd.md`.
- After the user's review, updated the PRD and design decisions document with the three requested changes, marked the PRD approved, and committed and pushed the documentation.

#### Decisions

The PRD settles minor open details with the simplest options, each marked **[PRD decision]** and listed in PRD Section 15 for the user's review:

1. Exercise library: sort by name A–Z or Z–A; 25 per page.
2. History: sort newest or oldest first; filter by exercise (using the session–exercise many-to-many relationship); 20 per page.
3. Bounds: RPE 1–10 in 0.5 steps; reps 1–100; template sets 1–20; weight up to 9,999.99.
4. Muscle group and equipment lists as in the prototype.
5. Built-in exercises loaded by a data migration.
6. Demo data created by a management command (demo account, no videos).
7. Empty workouts are named "Workout"; no session renaming.
8. Invalid autosave values are rejected with an inline error and the last valid value is kept (instead of the prototype's auto-uncheck).
9. Finishing a workout, or leaving edit mode, deletes unchecked sets, their videos, and empty exercises, after a warning.
10. "Remove set" removes the last set; each exercise keeps at least one set.
11. The exercise detail page shows the date each record was set.
12. Time zone set to America/Chicago with time-zone support on.

None of these significantly changes the approved scope. Items 1 and 2 add the sorting and pagination the course requires.

**User approval:** the user approved the PRD and all decisions above (including the America/Chicago time zone) with three changes. The PRD is marked **Approved**.

- **Item 7 changed:** empty workouts default to "Workout", and users can rename any workout (tap the name in the workout header).
- **Item 10 changed:** any individual set can be removed, not just the last. To keep rows uncluttered, the ✕ appears only in the workout's **Edit layout** mode (which replaces Reorder mode). Confirmation is required if the set is checked, has values, or has a video.
- **New item 13:** editing a completed workout requires an explicit **Save Changes** before anything, including videos, is permanently removed. **Cancel** deletes nothing. As a result, completed-workout edit mode does not autosave: all changes are held on the page and applied in one transaction on Save Changes. Attaching a video to a set that has none stays an immediate action on the detail page, because it removes nothing.

#### Corrections and Changes

- Three PRD decisions were changed by the user during review (items 7, 10, and the new item 13 above). The PRD, its user stories, validation, lifecycle rules, HTMX table, UI section, and test requirements were updated to match. The design decisions document records the same changes, and its "Details to Settle" section now points to the approved PRD.

#### Next Steps

- Wait for the user's approval before creating `CLAUDE.md` and the phased implementation plan (`/prd-to-plan`).
- Do not begin implementation.

---

### Session 6: Project Engineering Guidelines

**Date:** December 3, 2026

**AI Tool:** Claude Code

#### Prompts Used

- Approval of the three PRD design changes and the request for `CLAUDE.md`:

  > I approve all three design changes as described.
  >
  > Create CLAUDE.md in the project root using the approved PRD, design decisions, technical research, and Option A prototype.
  >
  > Include: Project purpose and approved scope; Technology stack and project structure; Coding standards and naming conventions; Database relationship requirements; Authentication, authorization, and video privacy requirements; Approved minimalist black and charcoal grey UI conventions; Django testing and TDD requirements; Ruff linting and formatting requirements; Instructions to complete only one implementation phase at a time; Automated testing and manual browser verification before completing each phase; Instructions to document actual verification results and corrections; PROMPTS.md maintenance requirements; Git commit and push requirements after each completed phase; Instructions to avoid unnecessary dependencies, features, and overengineering.
  >
  > Keep CLAUDE.md concise and practical. Reference the approved PRD rather than duplicating its entire contents. Update PROMPTS.md with Session 6: Project Engineering Guidelines. Commit and push the changes and verify that the working tree is clean. Do not begin implementation or create the phased implementation plan yet.

#### Work Completed

- Created `CLAUDE.md` in the project root, covering every requested topic. It points to the approved PRD, design decisions, research, and prototype as sources of truth rather than repeating them.
- Committed and pushed `CLAUDE.md` and this log entry.

#### Decisions

- The user approved the three PRD design changes as described in Session 5: renaming workouts, removing individual sets in Edit layout mode, and completed-workout edit mode with explicit Save Changes or Cancel.
- `CLAUDE.md` sets these engineering conventions, which were not specified in earlier documents:
  - Project layout: a `config` project package, an `accounts` app (custom user and account features), and a `training` app (exercises, templates, sessions, sets, records, history, videos).
  - Business rules live in `training/services.py`. Tests are split by area under each app's `tests/` package.
  - Static files, including vendored htmx and Bootstrap, go under `static/`. Videos go in a git-ignored `private_media/`.
  - Secrets and debug settings come from environment variables with local defaults (no dotenv dependency).
  - Manual verification results are recorded per phase in `docs/verification/phase-<N>.md`.
  - htmx validation errors return HTTP 422 with the re-rendered partial.

#### Next Steps

- Wait for the user's approval before creating the phased implementation plan (`/prd-to-plan`).
- Do not begin implementation.

---

### Session 7: Phased Implementation Planning

**Date:** December 3, 2026

**AI Tool:** Claude Code (`/prd-to-plan` skill)

#### Prompts Used

- `/prd-to-plan` with these instructions:

  > I approve CLAUDE.md and all the engineering conventions you described.
  >
  > Create a phased implementation plan for StrengthTrack using: CLAUDE.md; docs/plans/strengthtrack-prd.md; docs/plans/strengthtrack-design-decisions.md; docs/research/strengthtrack-research.md; The approved Option A prototype
  >
  > Divide the application into manageable, dependency-ordered implementation phases. For each phase, include: Objectives; Relevant PRD user stories; Implementation tasks; Automated tests; Manual browser verification checklist; Acceptance criteria; Definition of done
  >
  > Ensure every approved user story is covered by the plan. Include the custom user model before the first database migration and add private_media/ to .gitignore during Phase 1. Each phase must produce working, testable functionality before proceeding to the next phase. Include TDD for important business rules and security requirements. Include a final phase covering integration testing, security review, mobile usability, sample data, README documentation, and submission readiness. Leave REFLECTION.md for me to write in my own words after implementation. Keep the plan simple and realistic. My submission deadline is December 10, 2026. [...] Save the plan to docs/plans/strengthtrack-plan.md. Update PROMPTS.md with Session 7: Phased Implementation Planning. Wait for my review and approval before committing the plan or beginning implementation.

- Approval prompt:

  > I approve all nine implementation phases as proposed. The granularity is appropriate. Keep the phases separate and in their current dependency order. No merging or splitting is necessary. Keep simplicity a priority throughout implementation. Follow the approved PRD and Option A prototype without introducing unnecessary features or dependencies. Mark the implementation plan as approved and update Session 7 of PROMPTS.md with my approval. Commit and push the implementation plan and updated documentation to GitHub. Verify that the working tree is clean. Wait for my instructions before beginning Phase 1.

#### Work Completed

- Wrote `docs/plans/strengthtrack-plan.md`: architectural decisions (apps, models, URL patterns, authorization, frontend, media, settings), a standard definition of done, a schedule targeting December 10, a story coverage table, and nine vertical-slice phases. Each phase has its objectives, user stories, implementation tasks, automated tests (TDD marked), a manual verification checklist, acceptance criteria, and definition of done.
- The skill's default location (`./plans/`) was replaced by the user's requested path. The skill normally asks the user to approve the phase breakdown before writing; because the user asked for the full plan file to review, Claude wrote it and asked the breakdown questions in the review summary.

#### Decisions

Approved phases (the user approved all nine as proposed, with no merging or splitting):

1. Project foundation and accounts (custom user model before the first migration; `private_media/` git-ignored) — stories 1–7, 46, 47
2. Exercise library and custom exercises — stories 8–17
3. Workout templates (many-to-many through `TemplateExercise`) — stories 18–22
4. Start, log, finish, and discard a workout (many-to-many through `SessionExercise`) — stories 22–26, 24a, 28, 34, 35
5. Adjusting a workout in progress (Edit layout mode) — stories 29–31
6. Previous performance and personal records — stories 17, 27, 29, 32, 33
7. Workout history and edit mode (Save Changes / Cancel) — stories 24a, 36–41
8. Private lift videos — stories 6, 42–45
9. Integration, security review, mobile usability, demo data, README, and submission readiness — all stories

`REFLECTION.md` is left for the user to write after implementation.

**User approval:** the plan is marked **Approved**. The user confirmed the granularity, kept the phases separate and in their dependency order, and reaffirmed that simplicity is a priority: follow the approved PRD and Option A prototype with no unnecessary features or dependencies.

#### Corrections and Changes

- The first approval commit (`43ecc1d`) included the approved plan but not this Session 7 update, because a scripted text replacement failed while the commit still ran. A follow-up commit added the update.

#### Next Steps

- Committed and pushed the approved plan and documentation.
- Wait for the user's instructions before beginning Phase 1.

---

### Session 8: Phase 1 Implementation

**Date:** December 3, 2026

**AI Tool:** Claude Code (`/implement` skill, with `/tdd`)

#### Prompts Used

- `/implement`: "Begin Phase 1: Foundation and Accounts from the approved implementation plan at docs/plans/strengthtrack-plan.md. Follow CLAUDE.md, the approved PRD, the design decisions, and the Option A prototype. Implement only Phase 1. [...] Create the custom user model before running the first database migration. Add private_media/ to .gitignore. [...] Follow TDD for authentication, authorization, and validation requirements. Run all automated tests, Django system checks, Ruff linting, and Ruff formatting checks. [...] Wait for me to complete manual browser verification before marking Phase 1 complete, committing, or pushing. Do not begin Phase 2."
- TDD behavior approval: "I approve all three proposed test-first behaviors. [...] Record the actual TDD process, including failing tests before implementation and passing tests afterward, in PROMPTS.md."
- Manual verification report: "During manual browser verification, I noticed that the 'Your account has been deleted' success message appeared on the Workout page after signing in again. Investigate why the message persisted after login. Ensure the deletion confirmation appears on the login page and does not carry over into a subsequent authenticated session. Make the necessary correction, add a regression test, and rerun the automated checks. [...] The mobile layout otherwise looks good. Do not commit or begin Phase 2 yet."
- Phase approval: "I approve Phase 1 as complete. All core manual functionality checks, mobile layout, administrator access, and Git verification passed. I ran git status --short and confirmed that db.sqlite3, private_media/, .env, and .venv/ were not listed. I accept the account deletion message correction based on the passing automated regression test. I did not manually retest the correction, so document that accurately. [...] Commit and push all Phase 1 changes to GitHub. [...] Wait for my instructions before beginning Phase 2."
- Cycle approvals: the user approved each RED test as written, asked that email uniqueness also be enforced at the database level and covered by a test, asked that the temporary middleware removal be documented, and asked that account deletion require POST, the correct password, and an authenticated user, with video cleanup deferred to Phase 8.

#### Work Completed

- Created the Django project (`config`) and the `accounts` and `training` apps with uv.
- **Custom user model before the first migration:** `accounts.User` (email login, no username or name fields), with a manager that lowercases emails. `AUTH_USER_MODEL` was set, and the first migration (`accounts/0001_initial`) contains it. `migrate` was run only after that. (An empty 0-byte `db.sqlite3` with no tables appeared when `makemigrations` opened a connection; it was deleted, and no migration had been applied before the custom user existed.)
- Added `private_media/` to `.gitignore`.
- Settings:
  - environment-based secret key, debug, and allowed hosts, with local defaults;
  - `LoginRequiredMiddleware`;
  - fixed 30-day sessions;
  - the four password validators;
  - `America/Chicago` with `USE_TZ`;
  - `MEDIA_ROOT = private_media/` with no media route;
  - project `templates/` and `static/`.
- Accounts:
  - registration (logs in and opens the Workout tab);
  - login, with a generic error and the "ask the administrator" note;
  - POST-only logout;
  - an account page;
  - password change (stays logged in, with a confirmation message);
  - account deletion with password confirmation;
  - an email-based Django admin for password resets.
- UI: the Option A dark theme ported into the project stylesheet, a base layout (header with account icon, three bottom tabs with icons and labels, messages area), auth pages, account pages, and placeholder Workout, History, and Exercises tabs. Inline SVG icons; no icon library.
- Vendored Bootstrap 5.3.9 (CSS and JS bundle, with LICENSE) and htmx 2.0.11 (with LICENSE) under `static/vendor/`. CSRF is sent through `hx-headers` on `<body>`, and an `htmx-config` meta tag lets 422 responses swap.
- Added Ruff configuration to `pyproject.toml`, excluding Django migrations and Markdown files.
- Created `docs/verification/phase-1.md` with the automated results. The manual section is pending.

#### TDD Process (actual)

1. **Case-insensitive emails** (`accounts/tests/test_email_identity.py`)
   - **RED:** registering `Trent@Example.com` stored `Trent@example.com`. Django's default normalization lowercases only the domain. Failure: `AssertionError: Lists differ: ['Trent@example.com'] != ['trent@example.com']`.
   - **GREEN:** added a `normalize_email()` helper (strip and lowercase) used by the manager, `User.save()`, and the registration form's `clean_email()`; overrode `get_by_natural_key()` so login lowercases the typed email; added a database `UniqueConstraint(Lower("email"))` alongside `unique=True`. The migration had not been applied anywhere, so it was regenerated to include the constraint. The test passed.
   - **Follow-up tests** (written after GREEN, at the user's request, to cover the database level): `bulk_create` of a case-only duplicate (bypassing forms and `save()`) raises `IntegrityError`; the manager and `save()` store lowercase emails.
2. **Login required everywhere except login and registration** (`accounts/tests/test_login_required.py`)
   - The middleware had already been added while writing the settings, before the test existed. To show a genuine failing test, Claude **temporarily removed `LoginRequiredMiddleware`**.
   - **RED:** 5 subtests failed with `AssertionError: 200 != 302` for `/workout/`, `/history/`, `/exercises/`, `/accounts/`, and `/accounts/delete/`. (`/accounts/password/` already redirected, because Django's password change view has its own login check. Login and registration returned 200.)
   - **GREEN:** restored the middleware. Registration was already marked `@login_not_required`, and Django's login view is exempt by default. The test passed, and the cycle 1 test still passed.
3. **Account deletion requires the correct password** (`accounts/tests/test_delete_account.py`)
   - **RED:** the view only rendered the form, so a wrong password produced no error. Failure: `AssertionError: None is not true` on the password-error assertion.
   - **GREEN:** the form's `clean_password()` checks `user.check_password()`. The view (GET and POST only) deletes only on a valid POST, then logs out, deletes the user, and redirects to login. Anonymous users are blocked by the middleware. Video cleanup stays deferred to Phase 8. The test passed, and all 5 account tests passed.
- **REFACTOR:** no behavior refactor was needed. Ruff formatting afterward reflowed long lines, and `REQUIRED_FIELDS` and `Meta.constraints` were changed from lists to tuples to satisfy Ruff's `RUF012` rule. The tests were re-run and still passed.

#### Verification Results

- **Tests:** `uv run python manage.py test` ran 22 tests, OK. This includes the TDD tests and regular tests for:
  - registration (login after signup, password validators, mismatch, invalid email);
  - generic login errors and redirect to the Workout tab;
  - POST-only logout (GET returns 405);
  - password change;
  - deletion edge cases (GET doesn't delete, anonymous POST doesn't delete, other accounts are unaffected);
  - the 30-day session settings;
  - the admin pages;
  - the app shell (root redirect, active tab, vendored assets, CSRF header, no CDN).
- **Checks:**
  - `manage.py check`: no issues.
  - `makemigrations --check`: no changes.
  - `ruff check`: all checks passed. `ruff format --check`: all files formatted.
  - `check --deploy`: 6 warnings, all expected for local HTTP use with development defaults (recorded in the verification file).
- **Vendored files:** Bootstrap hashes match the official SRI values. The htmx file is byte-identical to the official npm package.
- **Layout:** headless Chrome at 360 px showed no horizontal overflow on six pages, and the screenshots matched the Option A theme.
- **Manual browser verification by the user (first pass):** found the deletion-message issue below; mobile layout reported as looking good.
- **After the correction:** 23 tests OK; `check` no issues; `makemigrations --check` no changes; Ruff lint and format checks passed.
- **Final manual verification by the user:** core account functionality, mobile layout, administrator access, and Git checks passed (`git status --short` did not list `db.sqlite3`, `private_media/`, `.env`, or `.venv/`). The deletion-message correction was **accepted based on the passing automated regression test and was not manually retested by the user.**
- **Phase 1 status:** complete, approved by the user. Recorded in `docs/verification/phase-1.md` and marked in the implementation plan.

#### Corrections and Changes

- **Ruff reformatted the research document:** Ruff 0.17 formats Python code blocks inside Markdown, and the first `ruff format .` rewrote the sketches in `docs/research/strengthtrack-research.md`. Claude reverted that file to its committed version and excluded `*.md` from Ruff.
- **New Ruff rules:** Ruff 0.17's defaults include import sorting and `RUF012`. Migrations were excluded as generated code, and the model code was fixed with tuples rather than silencing the rule.
- **Deletion message carried into the next session (found by the user during manual verification):**
  - **Cause:** login and registration use `auth_base.html`, which replaces the base layout's `body` block, and the messages area was inside that block. The login page never rendered the message, so Django kept it until the Workout tab rendered it after the next login.
  - **Regression test first:** `test_deletion_message_shows_on_login_page_and_not_after_next_login`. RED before the fix: `Couldn't find 'Your account has been deleted.'` in the login page response.
  - **Fix:** moved the messages markup into a shared `includes/messages.html`, used by both `base.html` and `auth_base.html`. The test passed, and the full suite passed (23 tests).
- **Dim text color:** the stylesheet's dim text color is slightly lighter than the prototype's (`#85868d` instead of `#6f7078`), for readable contrast on small hint text.

#### Next Steps

- Committed and pushed Phase 1 with a clean working tree.
- Wait for the user's instructions before beginning Phase 2.

---

### Session 9: Phase 2 Implementation

**Date:** December 3, 2026

**AI Tool:** Claude Code (`/implement` skill, with `/tdd`)

#### Prompts Used

- `/implement`: "Begin Phase 2: Exercise Library and Custom Exercises from the approved implementation plan [...] Keep the exercise library clean, simple, and easy to navigate on a phone. Maintain the existing black and charcoal grey theme. Avoid unnecessary features and overengineering. Follow TDD for important business rules, validation, and ownership requirements. [...] Aim for 5–10 minutes of manual testing, focusing on essential workflows and relying on automated tests for edge cases. Wait for my manual verification and approval before marking Phase 2 complete, committing, or pushing. Do not begin Phase 3."
- Approval of the TDD behaviors and the built-in list: "I approve all three proposed TDD behaviors and the list of 75 built-in exercises as presented. [...] I approve deferring the referenced-exercise deletion and archiving tests until the relevant template and workout models exist in later phases."
- Cycle approvals:
  - Cycle 1: "Ensure archived custom exercises are also included in the name uniqueness validation to prevent conflicts when restoring exercises. Verify that the data migration contains exactly 75 unique built-in exercises."
  - Cycle 2: "Ensure ownership restrictions are enforced on the server for all exercise queries and actions, not just by hiding buttons in the UI."
  - Cycle 3: "Ensure permanent deletion requires confirmation, a POST request, and ownership of the custom exercise. Keep the deletion logic in delete_or_archive_exercise() in services.py."
- Phase approval: "I approve Phase 2 as complete. All six manual browser verification checks passed [...] I did not encounter any issues requiring corrections. Ownership and privacy verification was accepted based on the passing automated tests rather than a separate manual two-account test. [...] Rerun all automated checks, commit and push all Phase 2 changes to GitHub [...] Do not begin Phase 3 until I provide instructions."

#### Work Completed

- **`Exercise` model** (`training`): optional owner (empty = built-in), name, muscle group and equipment choices (PRD 8.5), optional description, archived flag. Deleting a user cascades to their custom exercises.
- **Migrations:** `0001_initial` (model), `0002_load_builtin_exercises` (the 75 approved built-ins, listed inside the migration so it never changes with app code), `0003_exercise_name_constraints` (the case-insensitive unique constraints from TDD cycle 1).
- **Library (`/exercises/`):**
  - search by part of the name ignoring case, muscle and equipment filters, sort Name A–Z (default) or Z–A, 25 per page with Previous/Next and "Page X of Y", and a "Show archived" toggle that lists only the user's archived exercises;
  - all parameters live in the URL, are validated by a Django form (invalid values fall back to defaults), and are kept by the pagination links (`{% querystring %}`);
  - htmx re-renders only the results partial (Django's built-in template partials), with a 300 ms search delay, and pushes the URL. History-restore requests get the full page, and responses send `Vary: HX-Request`.
- **Custom exercises:** create and edit forms (name, muscle group, equipment, optional description), with inline errors.
- **Detail page (`/exercises/<id>/`):** name, muscle · equipment (plus Custom/Archived), description ("—" if empty), personal records showing "—" (Heaviest, Estimated 1RM, Most reps, 1RM–12RM), and "Last 5 workouts" with an empty state. Custom exercises have a ⋯ menu with Edit, and either Delete (opens a confirmation dialog) or Restore. Built-ins have no menu.
- **Services** (`training/services.py`): `visible_exercises`, `own_exercises`, `library_exercises`, `delete_or_archive_exercise`, `restore_exercise`.
- **UI:** Option A styles for selects, textareas, Django error lists, filter rows, list cards with Custom/Archived tags, the pager, record tiles, the dropdown menu, and the dialog. One new inline icon (`more.svg`).
- Created `docs/verification/phase-2.md` with the automated results. The manual section is pending.

#### TDD Process (actual)

Scaffolding (model, data migration, form, views, templates) was built first, deliberately leaving out the three rules under test so each test could fail on an assertion: no name uniqueness, lookups by ID alone, and a delete endpoint that only redirected.

1. **Exercise names unique ignoring case** (`training/tests/test_exercise_names.py`)
   - **RED:** `AssertionError: True is not false`. A custom "barbell BENCH press" was saved beside the built-in "Barbell Bench Press".
   - **GREEN:** the form's `clean_name()` rejects a name used by any built-in or any of the owner's exercises (archived included, at the user's request, so restoring never clashes), excluding the exercise being edited, with the message "An exercise named “…” already exists." Two database constraints were added: unique `Lower(name)` per owner, and unique `Lower(name)` among built-ins (a partial constraint, because SQLite treats empty owners as distinct). The test passed.
   - **Follow-up tests** (at the user's request): an archived exercise still reserves its name; after migrations there are exactly 75 built-ins with 75 unique names, none archived, covering every muscle group and equipment type. A second test that imported the migration's list directly was written and then removed as redundant, since the database test already proves what the migration loaded.
2. **Custom exercises private, built-ins read-only** (`training/tests/test_exercise_ownership.py`)
   - **RED:** 6 failures. `200 != 404` for the detail and edit pages of another user's exercise; `302 != 404` for edit POST, delete POST, and restore POST; and `Tuples differ: ('Stolen', bob) != ('Alice Secret Row', alice)`. Bob had renamed and taken ownership of Alice's exercise. That failure stopped the test before the built-in and library checks ran.
   - **GREEN:** every lookup goes through `visible_exercises(user)` (built-ins plus own: library and detail) or `own_exercises(user)` (own only: edit, delete, restore), so built-ins and other users' exercises return 404. The archived list uses only the user's own exercises. The whole test passed, including the built-in and library checks.
3. **Deleting an unused custom exercise removes it permanently** (`training/tests/test_exercise_delete.py`)
   - **RED:** `AssertionError: True is not false`. The exercise still existed after the delete POST.
   - **GREEN:** `delete_or_archive_exercise()` in `services.py` deletes the exercise. The view is POST-only and owner-scoped, and the UI asks for confirmation in a dialog first. The function's docstring notes that Phases 3 and 4 add the archive branch for exercises in use. The test passed.
- **REFACTOR:** none needed for behavior. Ruff required the forms' class-level dicts and list to change (labels and textarea rows moved into `__init__`, the sort choices became a tuple) and a nested `with` to be combined; the tests were re-run and passed.

#### Verification Results

- **Tests:** 44 tests, OK. Besides the TDD tests, regular tests cover search, each filter and their combination, both sort orders (case-insensitive), 25 per page, parameters kept across pages, invalid parameters, the htmx partial and history restore, archive listing and restore, create, required fields, edit, POST-only delete, and the built-in and custom detail pages.
- **Checks:** `manage.py check` no issues; `makemigrations --check` no changes; `ruff check` all checks passed; `ruff format --check` all files formatted.
- **Layout:** headless Chrome at 360 px showed no horizontal overflow on five library, detail, and form screens.
- **htmx:** a harness using the vendored htmx confirmed the debounced search and the filter and toggle triggers.
- **Manual browser verification by the user:** all six checks passed (search, filters, sort, and pagination; creation and duplicate-name validation; editing; deletion with Cancel and confirm; built-in detail and the empty archived view; mobile layout). No issues were found.
- **Ownership and privacy:** not manually tested with a second account; the user accepted it based on the passing automated tests.
- **Phase 2 status:** complete, approved by the user. Recorded in `docs/verification/phase-2.md` and marked in the implementation plan.

#### Corrections and Changes

- **Wrong test expectation:** the first search test expected "PULL" to match three exercises, but "Lat Pulldown" also contains "pull". The expectation was corrected; the code was right.

#### Next Steps

- Committed and pushed Phase 2 with a clean working tree.
- Wait for the user's instructions before beginning Phase 3.

---

### Session 10: Phase 3 Implementation

**Date:** December 3, 2026

**AI Tool:** Claude Code (`/implement` skill, with `/tdd`)

#### Prompts Used

- `/implement`: "Begin Phase 3: Workout Templates from the approved implementation plan [...] Keep workout creation and editing simple, intuitive, and mobile-friendly. [...] Implement the approved many-to-many relationship between workout templates and exercises using the intermediate model. Implement the referenced-exercise archiving behavior for exercises used by workout templates. Defer workout session references until Phase 4. [...] Wait for my manual verification and approval before marking Phase 3 complete, committing, or pushing. Do not begin Phase 4."
- Approval of the behaviors and editor approach: "I approve all three proposed TDD behaviors, the editor approach, and the normal tests as presented. The single-form editor with an explicit Save button fits my goal of keeping StrengthTrack simple and intuitive." The user asked that add/remove/reorder keep typed values without saving, that Cancel never modify a template, that templates with archived exercises stay editable and marked, that archived exercises can't be newly added, that saves be atomic, and that account deletion keep working with templates.
- Cycle approvals:
  - Cycle 1: "Ensure the validation rules are enforced on the server and through database constraints wherever applicable. Also verify that submitting an invalid edit to an existing template preserves its previously saved name, exercises, and target values."
  - Cycle 2: "Ensure ownership restrictions are enforced on the server for all template operations [...] Ensure crafted requests cannot add another user's custom exercise or a newly selected archived exercise. [...] Accurately document which validation rules are enforced by database constraints and which are enforced by server-side form validation."
  - Cycle 3: "Ensure archiving preserves the existing template, exercise reference, exercise position, and all saved target values. Ensure archived exercises can still be restored [...] and that restoring an exercise removes its archived warning from existing templates."
- Phase approval: "I have completed the Phase 3 manual browser verification, and all five checks passed. Everything worked as expected. [...] Commit Phase 3 with the message 'Add workout templates and exercise archiving (phase 3)' and push to GitHub. [...] Do not begin Phase 4 until I approve it."

#### Work Completed

- **Models:** `WorkoutTemplate` (user, name) with a many-to-many `exercises` field **through `TemplateExercise`** (position, set count, rep min/max, optional RPE min/max). The intermediary's exercise foreign key uses **RESTRICT**. Migrations `0004_workout_templates` and `0005_template_constraints`.
- **Single-form template editor** (`/templates/new/`, `/templates/<id>/edit/`):
  - name plus exercise rows with sets, reps (low–high), and RPE (low–high) as 16 px text inputs with numeric keyboards;
  - up, down, and remove buttons and the picker's add are htmx POSTs with an `action`; the server re-renders the rows from the posted values (Django template partials) **without saving**, so typed values are kept and leaving the page changes nothing;
  - **Save template** validates everything and saves in one transaction (`save_template`), renumbering positions 1, 2, 3, …;
  - an "Add exercise" bottom sheet (Bootstrap offcanvas) with live search; it lists built-ins plus the user's active custom exercises and marks rows already added as "Added".
- **Workout tab:** template cards sorted by name with exercise and set counts and exercise names, archived exercises struck through with "Remove or replace archived exercises before starting.", a ⋯ menu with Edit and Delete (confirmation dialog, POST only), "+ New template", and an empty state. Start buttons are shown disabled until Phase 4. The cards load in a fixed number of queries (prefetch).
- **Delete-or-archive:** a custom exercise used by a template is archived instead of deleted; the confirmation dialog says so in advance, and the success message explains it. Unused exercises are still deleted permanently.
- **Display polish after the visual check:** saved RPE values show as typed ("8", not "8.0"), and the RPE column label was shortened to "RPE" with "RPE is optional." added to the hint, so the column labels line up at 360 px.

#### TDD Process (actual)

Scaffolding (models, editor, picker, Workout tab) was built first, leaving out the three rules under test: no target validation, unscoped template and exercise lookups, and a delete that ignored references.

1. **Template targets follow PRD 9.1** (`training/tests/test_template_validation.py`)
   - **Mechanical fixes to the test before approval:** each invalid case first clears templates saved by an earlier case (otherwise the failures cascaded and the final `get()` raised an error), and the expected messages use a typographic apostrophe ("can’t") so HTML escaping doesn't break the match.
   - **RED:** 19 failures. All 12 invalid saves were stored (`AssertionError: True is not false`), and none of the 7 database rules existed (`IntegrityError not raised`). The valid save already passed.
   - **GREEN:** row-form validation with the PRD messages (sets 1–20; reps 1–100 with low ≤ high; RPE 1–10 in 0.5 steps, both or neither, low ≤ high) and a formset check (at least one exercise, no duplicates); five database constraints. The first run still accepted a lone RPE value in the database, because SQL treats a comparison with NULL as passing. The constraint was changed to require both values explicitly, and the unapplied migration was regenerated. The test passed.
   - **Follow-up test** (at the user's request): an invalid edit (renamed, reordered, one bad row) leaves the saved template unchanged and re-renders what was typed.
2. **Templates private; only visible, active exercises can be newly added** (`training/tests/test_template_ownership.py`)
   - **Mechanical fix to the test before approval:** the scaffolding's delete removed Alice's template, so `refresh_from_db()` raised an error; an "Alice's template still exists" assertion was added before it.
   - **RED:** 7 failures. `200 != 404` or `302 != 404` for the edit page, picker, Save, add and remove actions, and delete of Alice's template, plus `False is not true` because Bob's delete had removed it.
   - **GREEN:** `own_templates(user)` scopes every template lookup; `picker_exercises(user)` (built-ins plus own, active only) is used by the picker and the add action; `template_row_exercises(user, template)` allows a saved row to also keep an exercise already in that template, so an exercise archived later doesn't lock it; editor actions drop posted rows with exercises that aren't allowed. The test passed.
3. **A custom exercise used in a template is archived, not deleted** (`training/tests/test_exercise_delete.py`)
   - **RED:** `Couldn't find 'used in a template, so it will be archived'`; the dialog still offered a plain delete. (Confirming would also have failed, because RESTRICT blocks deleting a used exercise.)
   - **GREEN:** `exercise_is_in_use()` checks `exercise.templates` (Phase 4 adds workouts); `delete_or_archive_exercise()` archives used exercises and deletes unused ones, returning which it did; the detail page's dialog and the success message match. The test passed.
- **REFACTOR:** none needed for behavior. Ruff re-sorted imports and reformatted lines; the tests were re-run and passed.

#### Validation: form vs. database

| Rule | Server-side form validation | Database constraint |
|---|---|---|
| Sets 1–20 | Yes | Yes |
| Reps 1–100, low ≤ high | Yes | Yes |
| RPE both boxes or neither, 1–10, low ≤ high | Yes | Yes |
| RPE in 0.5 steps | Yes | No |
| At least one exercise | Yes | No (spans several rows) |
| No exercise twice in a template | Yes | Yes |
| Unique positions | Set by Save | Yes |
| Template name required, ≤ 100 characters | Yes | No (SQLite does not enforce the length; corrected in Session 11) |
| Own templates; visible exercises; archived only if already in the template | Yes (scoped lookups) | No |

#### Verification Results

- **Tests:** 64 tests, OK. Besides the TDD tests, regular tests cover:
  - editor actions (add keeps typed values and saves nothing, a duplicate add is ignored, up/down/remove keep values and order, the first and last move buttons are disabled, actions on an existing template change nothing until Save);
  - saving a new order with renumbered positions, and the edit form showing saved values;
  - the many-to-many relationship in both directions, deleting a template removing only its rows, and POST-only delete;
  - the Workout tab (name order, counts, names, confirmation dialog, empty state, a fixed query count);
  - picker search and "Added" marks;
  - archiving keeps the template row unchanged and restoring clears the warning; the editor marks archived exercises;
  - account deletion works when templates use custom exercises (RESTRICT does not block the cascade).
- **Checks:** `manage.py check` no issues; `makemigrations --check` no changes; `ruff check` all checks passed; `ruff format --check` all files formatted.
- **Layout and htmx:** 360 px headless Chrome screenshots with no horizontal overflow, and the picker harness described in `docs/verification/phase-3.md`.
- **Manual browser verification by the user:** all five checks passed (creating a template with the picker and editor actions; inline validation errors and Cancel; edit and delete with confirmation; archive and restore of a custom exercise used in a template; phone / 360 px layout). No issues were found.
- **Phase 3 status:** complete, approved by the user. Recorded in `docs/verification/phase-3.md` and marked in the implementation plan.

#### Corrections and Changes

- **Database RPE check allowed a lone value:** found by the cycle 1 test during GREEN; fixed by requiring both values explicitly (see above).
- **Display polish:** RPE shown as typed, and the shortened RPE label (see Work Completed).

#### Next Steps

- Committed and pushed Phase 3 with a clean working tree.
- Wait for the user's approval before beginning Phase 4.

---

### Session 11: Phase 4 Implementation

**Date:** December 3, 2026

**AI Tool:** Claude Code (`/implement` skill, with `/tdd`)

#### Prompts Used

- `/implement`: "Begin Phase 4: Start, Log, Finish, and Discard Workouts from the approved implementation plan [...] Keep the active workout interface extremely simple, intuitive, and mobile-friendly. [...] Use TDD for important business rules, validation, and ownership requirements. Present the proposed TDD behaviors for my approval before implementation. [...] Wait for my manual verification and approval before marking Phase 4 complete, committing, or pushing. Do not begin Phase 5."
- Approval of behaviors and approach: "I approve all three proposed TDD behaviors, the normal tests, and the recommended Workout tab approach." The user asked for an independent copy, progress that survives refresh, navigation, and logout/login, weight in pounds only, clear inline errors that never overwrite valid values, a simple and obvious check/uncheck, a Finish warning about unchecked sets, a confirmed Discard that leaves templates and past workouts alone, and server-side ownership for every session and set operation. Deferring exercise additions and other active-workout adjustments to Phase 5 was approved.
- Cycle approvals:
  - Cycle 1: "Ensure that [the start copies the template name, order, targets, and planned sets; new sets are blank and unchecked; it is a single atomic transaction; the template is unchanged; the one-active rule applies to template and empty workouts and is enforced by the database; templates with archived exercises cannot be started]. [...] Document [...] the reason for updating the Workout tab query-count test."
  - Cycle 2: "Ensure [...] Zero weight is accepted for bodyweight exercises. RPE remains optional. Checked sets cannot be changed into an invalid state. Unchecking a set preserves its entered weight, reps, and RPE. Rechecking assigns the next completion order. Quickly entering values and tapping the completion checkmark does not lose data or cause conflicting HTMX requests. [...] Accurately document which validation rules are enforced by database constraints and which are enforced by server-side form validation."
  - Cycle 3: "Ensure [...] Canceling the confirmation leaves the workout unchanged. [...] Remaining sets are renumbered while preserving their actual recorded values and completion order. Finishing and cleanup occur within a single atomic transaction. Completed workouts cannot be modified through active workout endpoints. [...] Verify the HTMX autosave behavior in the browser, particularly when quickly entering values and tapping the completion checkmark or Finish button. [...] Do not claim SQLite enforces decimal precision or character length solely through field declarations."

- Phase approval: "I have completed manual browser verification for Phase 4. All seven checks passed [...] No additional issues were discovered during my manual verification. I approve Phase 4 as complete." The user asked to record the results, finalize this entry, mark the phase complete in the plan, re-run all checks, verify nothing sensitive is staged, commit, push, and confirm a clean, synchronized tree, and not to begin Phase 5.
#### Work Completed

- **Models:** `WorkoutSession` (user, name, started and finished times, a per-session check counter) with a many-to-many `exercises` field **through `SessionExercise`** (position and copied rep/RPE targets; exercise foreign key uses **RESTRICT**); `SessionSet` (position, weight in pounds, reps, RPE, checked flag, check order). Migrations `0006_workout_sessions`, `0007_one_active_session`, `0008_session_set_constraints`.
- **Services** (`training/services.py`): `start_session` and `start_empty_session` (atomic copy; one-active and archived-exercise checks), `save_set_field`, `toggle_set`, `rename_session`, `finish_session` (atomic cleanup and renumbering), `discard_session`, and scoped lookups `own_sessions`, `own_active_sessions`, `own_active_sets`. `exercise_is_in_use` now also checks workouts, so a custom exercise used by any workout is archived instead of deleted.
- **Workout tab:** opens the active workout directly; the back arrow goes to `/workout/?list`, which shows a "Resume workout" card and disabled Start buttons while a workout is active. "Start an empty workout" creates a workout named "Workout".
- **Active workout page:** an editable name (autosaved), exercise cards with targets, set rows (number · previous "—" until Phase 6 · lb · reps · RPE · video placeholder · ✓), autosave on change with a "Saved" / "Not saved" status and inline errors under the row, a green row and ✓ for checked sets, a ⋯ menu with Discard (confirmation dialog), and Finish (confirmation dialog: "Only checked sets are saved. Unchecked sets will be discarded.").
- **Request ordering:** every request on the workout page (autosave, check, rename, Finish) shares one htmx queue (`hx-sync="#session-page:queue all"`), so a value typed just before tapping ✓ or Finish is saved first. Finish over htmx answers with `HX-Redirect`.
- **Completed workout page** (`/history/<id>/`): a simple read-only summary of the kept sets; Phase 5 builds history fully.
- **Workout tab query-count test:** changed from 4 to 5 queries, because the Workout tab now also looks up the user's active workout (to redirect to it or show the Resume card). The template cards still load in a fixed number of queries.

#### TDD Process (actual)

Scaffolding (models, URLs, views, templates) was built first, leaving out the rules under test: no copying or one-active check, no set validation or check rules, and a finish that only set the finish time.

1. **Start copies a template into an independent session** (`training/tests/test_session_start.py`)
   - **Change to the draft before approval:** the archived-exercise case first converted a built-in into a custom exercise; it was replaced with a custom "Pin Press" in a second template.
   - **RED:** `AssertionError: Lists differ: [] != [<Exercise: Barbell Bench Press>, <Exercise: Back Squat>]`; nothing was copied.
   - **GREEN:** atomic `start_session` (archived check naming the exercise, then copy of exercises, order, targets, and blank planned sets), `_create_session` with the one-active check and an `IntegrityError` backstop, and the partial unique constraint `one_active_session_per_user`. The test passed; full suite 65 tests OK.
   - **Follow-up test:** an empty workout is named "Workout" and a second start is refused. Full suite 66 tests OK.
2. **Autosave validation and checking sets** (`training/tests/test_set_logging.py`)
   - **Mechanical fix before approval:** the first run had 6 errors and 5 failures. The scaffolding stored weight 10000, which can't be read back from a 6-digit decimal column (`decimal.InvalidOperation`), so later cases crashed. Each invalid case now first restores the valid values.
   - **RED:** 11 failures. Every invalid weight, reps, and RPE autosave was accepted (`200 != 422`, or the message was missing), and checking an empty set succeeded (`200 != 422`).
   - **GREEN:** `SetFieldForm` ranges and PRD messages (weight 0–9,999.99 with up to 2 decimals, reps 1–100, RPE 1–10 in 0.5 steps, all optional); `save_set_field` refuses to clear weight or reps on a checked set; `toggle_set` requires weight and reps to check, takes the next check number from the session counter in one transaction, and on uncheck clears only the check and its number; database constraints on set ranges and checked-set consistency, plus session-exercise uniqueness and valid copied targets. The test passed; full suite 67 tests OK.
3. **Finish needs a checked set and keeps only checked sets** (`training/tests/test_session_finish.py`)
   - **RED:** `AssertionError: '/history/1/' != '/sessions/1/'`; a workout with nothing checked was finished anyway.
   - **GREEN:** atomic `finish_session`: refuses with "Check at least one set before finishing.", deletes unchecked sets and exercises left with no sets, renumbers exercises and sets 1..n (values and check order kept), and sets the finish time. The test passed; full suite 68 tests OK.
- **After the cycles:** the session, set, rename, finish, discard, start, and completed-page views were switched from unscoped lookups to `own_sessions`, `own_active_sessions`, `own_active_sets`, and `own_templates`. The ownership tests were written after this change, so they were not run RED first.
- **REFACTOR:** none needed for behavior. Ruff reformatted the new test files; the tests were re-run and passed.

#### Validation: database vs. server

SQLite does not enforce a `CharField`'s `max_length` or a `DecimalField`'s `decimal_places`, so those rules are form-only.

| Rule | Server-side (form or service) | Database constraint |
|---|---|---|
| Weight 0–9,999.99 lb | Yes | Yes |
| Weight at most 2 decimals | Yes | No |
| Reps whole number 1–100 | Yes | Yes |
| RPE 1–10 | Yes | Yes |
| RPE in 0.5 steps | Yes | No |
| Checking needs weight and reps; a checked set keeps them | Yes | Yes |
| Check order only on checked sets | Set by the service | Yes |
| One active workout per user | Yes | Yes |
| No exercise twice in a workout; valid copied targets | Copied from a valid template | Yes |
| Workout name required, ≤ 100 characters | Yes | No |
| Finish needs a checked set; cleanup and renumbering | Yes (one transaction) | No |
| Ownership; logging endpoints only on the active workout | Yes (scoped lookups → 404) | No |

#### Verification Results

- **Tests:** 82 tests, OK (18 new). Besides the TDD tests, regular tests in `training/tests/test_sessions.py` cover:
  - another user's session, set, template start, rename, finish, discard, and completed page all return 404 and change nothing; another user's set is 404 even with your own session id;
  - a completed workout can't be changed through the active-workout endpoints (404), and its session page redirects to the completed page;
  - finishing leaves the template unchanged; Discard is behind a confirmation dialog, deletes only that workout and its sets, keeps past workouts and templates, and a new workout can start afterwards; Finish and Discard are POST only;
  - rename autosave and validation (blank, spaces, over 100 characters → 422, saved name kept);
  - the Workout tab redirect, the Resume card and disabled Start buttons, an autosaved value surviving logout and login, and the set-row inputs (`inputmode`, no `type="number"`);
  - the many-to-many relationship through `SessionExercise`; a custom exercise used only in an active or a finished workout is archived; account deletion works with workouts using custom exercises;
  - Finish over htmx returns `HX-Redirect` (refused → the workout, finished → the completed page).
- **Checks:** `manage.py check` no issues; `makemigrations --check` no changes; `ruff check` all checks passed; `ruff format --check` 41 files formatted.
- **Browser (headless Chrome):** the fast-entry harness passed (autosaves ran before the check and before Finish; nothing lost), and 360 px screenshots showed no horizontal overflow. Details in `docs/verification/phase-4.md`.
- **Manual browser verification by the user (December 3, 2026):** all seven reported checks passed: starting a workout with the Resume card and disabled Start buttons; autosave and validation; checking and unchecking; resuming after logout and login; Finish (refusal, Cancel, only checked sets kept); Discard without affecting templates; 360 px layout without horizontal scrolling. No issues were found. The two-account privacy check was not among the reported checks, so it is recorded as not manually verified; it is covered by the automated ownership tests.
- **Phase 4 status:** complete, approved by the user. Recorded in `docs/verification/phase-4.md` and marked in the implementation plan.

#### Corrections and Changes

- **Harness false result:** the first harness run reported the completed page didn't contain "190 × 5". The harness page lacked `<meta charset>`, so its own "×" was misread; the app's data and page were correct. The harness was fixed and re-run, and passed.
- **Display fixes from the 360 px screenshots:** dimmed placeholders (the target reps looked like saved values), and a visible disabled style for "Start an empty workout".
- **Archive dialog wording:** "used in a template or workout". The Phase 2 test's expected text was updated to match.
- **Inaccurate database claim corrected:** the Phase 3 records (`docs/verification/phase-3.md` and Session 10) said the database enforces the template name's length; SQLite does not, so both now say "No". The cycle 2 summary in this session's chat made the same mistake for weight decimals and name length; the tables above are the corrected version.
- **Local dev database:** removing the harness account also cleared all login sessions in the local development database.

#### Next Steps

- Committed and pushed Phase 4 with a clean working tree.
- Wait for the user's approval before beginning Phase 5.

---

### Session 12: Phase 5 Implementation

**Date:** December 3, 2026

**AI Tool:** Claude Code (`/implement` skill, with `/tdd`)

#### Prompts Used

- `/implement`: "Begin Phase 5: Active Workout Adjustments from the approved implementation plan. [...] Add exercises to active workouts using the searchable exercise picker. Add additional sets. Implement Edit layout mode for removing individual sets, removing exercises, and reordering exercises. Require confirmation before removing sets containing recorded values or completed work. Allow empty, unchecked sets to be removed immediately. [...] Present the proposed TDD behaviors and normal tests for my approval before implementation. [...] Wait for my manual verification and approval before marking Phase 5 complete, committing, or pushing. Do not begin Phase 6."
- Approval: "I approve all three proposed TDD behaviors, the normal tests, and the UI approach, including starting newly added exercises with one empty set." The user asked to keep the logging screen uncluttered; reuse the existing picker and dialog styling; leave all data unchanged when a removal is canceled; treat zero weight as a recorded value; never lose saved values when adding, removing, or reordering; keep completion order and an increasing check counter; make layout changes and renumbering atomic; keep htmx updates from interfering with autosave, checkmarks, or Finish; and keep templates unchanged.

- Phase approval: "I have completed Phase 5 manual browser verification. All of the following checks passed [...] Two-account privacy and archived exercise restrictions were verified through automated tests rather than manually. No additional issues were discovered during manual verification. I approve Phase 5 as complete." The user asked to record the results, finalize this entry, mark the phase complete, re-run all checks, verify nothing sensitive is staged, commit with the message "Add active workout adjustments and edit layout mode (phase 5)", push, and confirm the hash, a clean tree, and sync, and not to begin Phase 6 until approved.
#### Approved Decisions

- **Add set:** a button at the bottom of each exercise card appends an empty row.
- **Add exercise:** the existing bottom-sheet picker with live search; exercises already in the workout show "Already added"; archived exercises are not listed. A new exercise goes to the end with **one empty set** and no targets.
- **Edit layout mode:** turned on from the ⋯ menu and off with Done. Cards show ↑ ↓ ✕; each set row shows ✕ in place of the video button. Outside Edit layout the rows are unchanged.
- **Confirmation is decided by the server:** ✕ on an empty, unchecked set removes it at once. For a set with any value (weight 0 included) or a checked set, the server deletes nothing and returns a small "Remove set?" dialog; only its Remove button deletes. Removing an exercise always asks. Cancel sends nothing.
- **Last set:** an exercise keeps at least one set; its ✕ is disabled and the server refuses with "An exercise keeps at least one set. Remove the exercise instead."
- Removing renumbers positions 1..n and keeps other sets' values and completion order; the check counter never goes back. All requests join the page's single htmx queue. Templates are never written.
- **TDD behaviors:** (1) removing a set follows the confirmation, last-set, and renumbering rules; (2) adding an exercise is limited to allowed, new exercises; (3) every new endpoint is 404 for another user's or a completed workout and changes nothing.
- **Normal tests:** add set; reorder; remove exercise (confirmation, deletes its sets, renumbers, empty workout allowed); picker search, "Already added", archived hidden; building an empty workout from scratch through Finish; autosave, check, and Finish still work; POST only; Edit layout markup.

#### TDD Process (actual)

Scaffolding was built first for each cycle, leaving out the rules under test.

1. **Removing a set follows the confirmation, last-set, and renumbering rules** (`training/tests/test_set_removal.py`)
   - **Scaffolding:** the `training:set-remove` endpoint (scoped to the user's active workout), the `exercise_card` partial, the "Remove set?" dialog partial and `#dialog-slot`, a hidden ✕ on each set row (disabled on an exercise's only set), and a `remove_set()` that simply deleted the set.
   - **RED:** `AssertionError: Lists differ` at line 64. After removing the empty set 2, set 3 still had position 3 instead of 2 (no renumbering). The test stops at the first failure; the scaffolding also deleted immediately, so the later confirmation and last-set steps were not reached.
   - **GREEN:** atomic `remove_set(session_set, confirmed)`: refuses the last set ("An exercise keeps at least one set. Remove the exercise instead."), raises `ConfirmationNeeded` without deleting when `has_recorded_work()` (checked, or any of weight, reps, RPE entered, weight 0 included) and the request is not confirmed, otherwise deletes and renumbers the exercise's sets 1..n. The check counter and other sets' values and check order are not touched. The test passed; full suite 83 tests OK.
2. **Adding an exercise is limited to allowed, new exercises** (`training/tests/test_session_add_exercise.py`)
   - **Scaffolding:** the picker endpoint (`training:session-exercise-picker`, "Already added" marks, archived hidden), the `training:session-exercise-add` endpoint with an unscoped exercise lookup, the `cards` partial, the "+ Add exercise" button and bottom sheet, and `add_exercise()` (end position, one empty set) without the duplicate check.
   - **Mechanical fix to the scaffolding before approval:** the first run raised `IntegrityError: UNIQUE constraint failed: training_sessionexercise.session_id, training_sessionexercise.exercise_id` (the Phase 4 database constraint caught the duplicate and the request crashed). The scaffolding now turns that database error into a generic refusal ("This exercise can’t be added."), so the test fails on an assertion.
   - **RED:** `AssertionError: False is not true : Couldn't find 'Barbell Bench Press is already in this workout.'` at line 82 (the duplicate got only the generic refusal). Adding the built-in and the own custom exercise already passed.
   - **GREEN:** the add view validates the posted id with a new `AddExerciseForm` (a `ModelChoiceField` limited to `picker_exercises(user)`: built-ins plus the user's active custom exercises), so unknown, blank, malformed, archived, and other users' ids are invalid and return 404 without a server error. `add_exercise()` refuses a duplicate with "{name} is already in this workout." (422, shown above the cards); the database uniqueness constraint stays as the backstop. The new exercise goes at the end with one empty, unchecked set and no targets, in one transaction. The test passed; full suite 84 tests OK.
3. **Every new endpoint works only on the user's own active workout** (`training/tests/test_session_adjust_access.py`)
   - **Scaffolding:** Add set (`training:session-set-add`), move up/down (`training:session-exercise-move`), and remove exercise (`training:session-exercise-remove`, always confirmed through the server-sent dialog), with their services (`add_set`, `move_exercise`, `remove_exercise`, each atomic and renumbering) and an **unscoped** exercise lookup (workout id and exercise id only). Edit layout mode: an "Edit layout" item in the ⋯ menu, a Done bar, ↑ ↓ ✕ on each card, and ✕ in place of the video button, all hidden outside Edit layout.
   - **Mechanical fixes to the test before approval:** (a) the "own workout id with another user's ids" case wrongly included the picker and Add exercise, which take only a workout id (Bob's own active workout, so 200 was correct); that case now covers only the endpoints that take exercise or set ids. (b) Each wrongly accepted request changed data and made later attempts fail too; each attempt now runs inside a savepoint that is rolled back.
   - **RED:** 6 failures, all `AssertionError: 200 != 404`: Add set, move, and remove exercise accepted Bob's requests on Alice's active workout and Alice's requests on her own finished workout. The picker, Add exercise, and set removal already returned 404 (they were scoped in cycles 1–2), and so did the mixed-id attempts (the lookup already requires the exercise to belong to the workout in the URL).
   - **GREEN:** `own_active_items(user, session_pk)` scopes the exercise lookup of Add set, move, and remove exercise to the user's own active workout and to the workout in the URL. The test passed; full suite 85 tests OK.
- **REFACTOR:** the confirmation dialog and card rendering were pulled into small view helpers (`confirm_dialog`, `render_card`, `render_cards`) shared by set and exercise removal. Ruff sorted imports and reformatted lines; the tests were re-run and passed.
- Further cycle approval prompts: Cycle 1 GREEN: "Ensure that: Empty, unchecked sets are removed immediately. Any recorded value, including zero weight, requires confirmation [...] The completion counter never decreases or reuses previous completion numbers." Cycle 2 GREEN: "Unknown, blank, and malformed exercise IDs are handled safely without server errors. Duplicate exercises are rejected with a clear message naming the exercise. Retain the database uniqueness constraint as a backstop." Cycle 3 GREEN: "Mixed workout, exercise, and set IDs are rejected. Completed workouts cannot be modified through active-workout endpoints. [...] Verify the Edit layout controls, exercise picker, confirmation dialogs, and HTMX interactions in the browser. Pay particular attention to rapid autosave followed by layout adjustments and confirmation cancellation."

#### Work Completed

- **Services** (`training/services.py`): `add_exercise`, `add_set`, `move_exercise`, `remove_exercise`, `remove_set`, `has_recorded_work`, `own_active_items`, and a `ConfirmationNeeded` signal. Each change runs in one transaction and renumbers positions 1..n where needed. The check counter is never changed by layout actions.
- **Forms:** `AddExerciseForm` (exercise limited to the picker's list) and `MoveExerciseForm` (up or down).
- **Endpoints** (all POST except the picker, all scoped to the user's own active workout): `session-exercise-picker`, `session-exercise-add`, `session-set-add`, `session-exercise-move`, `session-exercise-remove`, `set-remove`.
- **Workout page:**
  - "+ Add set" on each card as a quiet text button, and "+ Add exercise" below the cards, opening the existing bottom-sheet picker (live search, "Already added", archived hidden; picking closes the sheet).
  - Edit layout mode from the ⋯ menu, with a Done bar: ↑ ↓ ✕ on each card and ✕ in place of each set's video button; hidden outside Edit layout.
  - Confirmations come from the server as a small dialog (same style as Finish and Discard) in `#dialog-slot`; Cancel only closes it.
  - Every new request joins the page's single htmx queue, so autosave, ✓, layout changes, and Finish run in order.
- No model changes and no migrations. Templates are never written by any Phase 5 action.

#### Validation: database vs. server

| Rule | Server-side (form or service) | Database constraint |
|---|---|---|
| Only built-in or own active custom exercises can be added | Yes | No |
| No exercise twice in a workout | Yes (named message) | Yes (backstop) |
| Confirmation for recorded work; removing an exercise always asks | Yes | No |
| An exercise keeps at least one set | Yes | No |
| Move direction up or down | Yes | No |
| Renumbering after removal or move | Yes (atomic) | No |
| Own active workout only; ids must belong to the workout in the URL | Yes (scoped lookups → 404) | No |

#### Verification Results

- **Tests:** 95 tests, OK (13 new). Besides the TDD tests, regular tests in `training/tests/test_session_adjustments.py` cover:
  - Add set appends an empty row at the next position and keeps other values;
  - ↑/↓ swap positions, the ends don't move, an invalid direction is 422, values and check order are kept, and the first ↑ and last ↓ are disabled;
  - removing an exercise asks first, then deletes its sets and renumbers the rest; removing every exercise leaves a valid empty workout and the template unchanged;
  - picker search, one "Already added", archived and other users' exercises hidden; malformed ids (`abc`, `1.5`, `-1`, `0`) are 404;
  - an empty workout built from scratch (two exercises, an added set, one checked set, one entered but unchecked) finishes with only the checked set;
  - every adjust endpoint is POST only; Edit layout markup (menu item, tools, ✕ per set, the sole set's ✕ disabled, Add set, Add exercise).
- **Checks:** `manage.py check` no issues; `makemigrations --check` no changes; `ruff check` all checks passed; `ruff format --check` 45 files formatted.
- **Browser (headless Chrome):** the interaction harness passed (autosave always ran before the ✕, ✓, ↑, and Add set that followed it; Cancel left data unchanged; the picker marked and closed), and 360 px screenshots of normal mode, Edit layout, and the picker showed no horizontal overflow. Details in `docs/verification/phase-5.md`.
- **Manual browser verification by the user (December 3, 2026):** all eight reported checks passed: clean normal screen; adding sets; removing sets (Cancel, weight-0 protection, renumbering, last set kept); reordering and removing exercises with values kept and leaving Edit layout; picker search and add; an empty workout built from scratch and finished; templates unchanged; 360 px without horizontal scrolling. Two-account privacy and archived-exercise restrictions were not checked manually; the user accepted them based on the automated tests. No issues were found.
- **Phase 5 status:** complete, approved by the user. Recorded in `docs/verification/phase-5.md` and marked in the implementation plan.

#### Corrections and Changes

- **Cycle 2 scaffolding crashed instead of failing:** fixed before approval (see TDD Process).
- **Cycle 3 test cascaded and included two endpoints wrongly:** fixed before approval (see TDD Process).
- **"+ Add set" cluttered the logging screen:** restyled as a quiet text button after the 360 px screenshots.
- **Move direction read without a form:** now validated by `MoveExerciseForm`.
- **Stale screenshot:** the dev server ran with `--noreload` and served the cached template; it was restarted and the screenshot retaken.
- **Cleanup:** this time only the temporary account's own login sessions were deleted (in Phase 4, all dev-database sessions had been cleared).

#### Next Steps

- Committed and pushed Phase 5 with a clean working tree.
- Wait for the user's approval before beginning Phase 6.

---

### Session 13: Phase 6 Implementation

**Date:** December 3, 2026

**AI Tool:** Claude Code (`/implement` skill, with `/tdd`)

#### Prompts Used

- `/implement`: "Begin Phase 6: Previous Performance and Personal Records from the approved implementation plan. [...] Display previous performance beside each set using the most recent completed workout containing that exercise, regardless of which template was used. Match previous performance by set number. [...] Implement personal records for heaviest weight, best weight for exact rep counts 1–12, most reps, and estimated one-rep max. [...] Implement provisional PR badges based on completion order rather than set position. [...] Tied records must not trigger a new PR badge. Zero-weight sets qualify only for the most-reps record. [...] Present the proposed TDD behaviors, normal tests, and implementation approach for my approval before writing code. [...] Do not begin Phase 7."
- Approval: "I approve all three proposed TDD behaviors, the normal tests, and the overall implementation approach, with the following clarifications: [...] Prefer wrapping previous performance text instead of truncating important weight, rep, or RPE information at 360px. Ensure estimated 1RM comparisons do not introduce intermediate rounding errors or incorrectly award PRs for mathematically equivalent results. Round only for display. Use deterministic ordering when workout timestamps are identical. Keep official records separate from provisional active-workout records. Ensure PR badges recalculate correctly after editing, unchecking, removing, or reordering sets and exercises. Preserve autosave behavior and avoid replacing inputs while the user is typing. Keep database query counts from growing unnecessarily with the number of exercises. [...] Test historical edits and deletions at the service/model level for now. Do not implement Phase 7 history editing features early."

- Phase approval: "All seven Phase 6 manual verification checks passed [...] Two-account privacy was covered by automated tests rather than manually verified. Phase 6 is approved." The user asked to record the results, mark the phase complete, re-run all checks, review Git status for anything sensitive, commit with the message "Add previous performance and personal records (phase 6)", push, confirm the hash, test count, clean tree, and sync, and not to begin Phase 7 yet.
#### Approved Decisions

- **Previous performance:** for each exercise, the user's most recent finished workout (by start time; **ties broken by the later-created workout**) with at least one checked set of that exercise, from any template, never the current workout. Row *n* shows that workout's checked set *n* as `225 × 5 @8` (no `@` part without RPE) or "—"; the card header shows its date or "No previous workout". Loaded in a fixed number of queries.
- **Official records** (computed, never stored; `Decimal`, no SQL math): heaviest weight and best weight for exact reps 1–12 (weight > 0); most reps (any weight, 0 included); estimated 1RM (weight > 0; 1 rep = the weight; 2–10 reps = weight × (1 + reps / 30); none above 10). Each keeps the date it was first reached. RPE is ignored. Comparisons are exact; rounding to 0.1 lb is for display only.
- **Provisional badges:** start from the official records (finished workouts only) and walk the current workout's checked sets in completion order; a set earns a badge for each record it strictly beats or establishes; ties earn nothing. Official and provisional records are kept separate. Badges are recalculated on every response, so edits, unchecks, removals, and reordering are reflected.
- **Workout page:** the previous text **wraps** rather than being cut off at 360 px; "New PR · …" appears under a row in green. Check responses update every badge of that exercise out of band; autosave responses update badges out of band without replacing any input.
- **History sheet** (bottom sheet, loaded with htmx) and the **exercise detail page** share one partial: records with dates, "Estimated" 1RM to 0.1 lb, best weight 1–12 reps, and the last 5 workouts.
- **Privacy:** every query is limited to the user's own sessions; another user's custom exercise is 404.
- **Phase 7 boundary:** historical edits and deletions are tested at the service/model level only; no history editing is built now.
- **TDD behaviors:** (1) previous performance selection and set matching; (2) official records per PRD 9.4; (3) provisional badges in check order with strict improvement.

#### TDD Process (actual)

1. **Previous performance picks the right workout and matches by set number** (`training/tests/test_previous_performance.py`)
   - **Scaffolding:** `Previous` (date and rows by set number) and `previous_performance(user, session)` returning an empty result.
   - **RED:** `AssertionError: {} != {<bench>: Previous(date=2026-01-05, rows={1: '225 × 5 @8', 2: '232.5 × 3'}), <pull-up>: Previous(date=2026-01-01, rows={1: '0 × 12'}), <squat>: Previous(date=2026-01-03, rows={1: '305 × 5'})}` at line 96.
   - **GREEN:** `previous_performance()` annotates each of the session's exercises with a subquery for the latest qualifying workout (the user's, finished, not this session, with a checked set of that exercise; ordered by start time, then the later-created workout), then reads only those workouts' checked sets in one more query. Rows are keyed by set number and formatted by `set_text()` (`225 × 5 @8`; weight 0 shown as `0`; no `@` part without RPE). Nothing is written to the current workout. The test passed; full suite 96 tests OK.
2. **Official records follow PRD 9.4** (`training/tests/test_records.py`)
   - **Design note before the test:** `Decimal` division rounds 5/30 to 28 digits, so 240 × (1 + 5/30) would come out slightly above 280 and wrongly beat 280 × 1. The estimated 1RM is therefore computed as an exact fraction (`fractions.Fraction`, standard library): weight × (30 + reps) / 30. Rounding is for display only.
   - **Scaffolding:** `Record` (value and date) and `official_records(user, exercise)` returning an empty result.
   - **Change to the draft before presenting it:** an unclear last assertion was replaced with a direct check that Barbell Row 200 × 5 gives exactly 700/3.
   - **RED:** `AssertionError: {} != {'Heaviest': Record(280, 2026-01-03), '1RM': Record(280, 2026-01-03), '5RM': Record(240, 2026-01-02), '12RM': Record(185, 2026-01-01), 'Most reps': Record(20, 2026-01-02), 'Est. 1RM': Record(Fraction(280, 1), 2026-01-02)}` at line 94.
   - **GREEN:** `set_record_values(weight, reps)` lists what one checked set can claim (weight 0 → most reps only; exact reps 1–12; estimated 1RM = the weight for a single, `Fraction(weight) × (30 + reps) / 30` for 2–10 reps, none above 10; RPE never read). `apply_set()` updates a records dict and returns the labels it strictly beat or established, so ties keep the earliest date. `official_records(user, exercise)` reads the user's checked sets of finished workouts in the order they were done and applies them. Nothing is stored. The test passed; full suite 97 tests OK.
3. **Provisional PR badges follow check order and strict improvement** (`training/tests/test_pr_badges.py`)
   - **Scaffolding:** `pr_badges(user, session)` returning an empty result.
   - **RED:** `AssertionError: {1: [], 2: [], 3: [], 4: []} != {1: [], 2: ['Heaviest', '5RM', 'Est. 1RM'], 3: [], 4: ['Most reps']}` at line 102 (no badges at all).
   - **GREEN:** `pr_badges(user, session)` copies the official records per exercise (finished workouts only, the current workout excluded), then applies the session's checked sets in check order with the same `apply_set()` used for official records; a set gets the labels it strictly beat or established. Official records are never changed by it. Two queries however many exercises. The test passed; full suite 98 tests OK.
- **REFACTOR:** `official_records()` and `pr_badges()` now share `records_by_exercise()` (one query for any number of exercises). The three TDD tests were re-run and passed.
- Further cycle approval prompts: Cycle 1 GREEN: "Ensure that: Previous performance is selected independently for each exercise. [...] Current workout values are never automatically overwritten or populated with previous performance." Cycle 2: "I also approve using Python's built-in Fraction module for exact estimated 1RM comparisons. [...] Missing records display a dash rather than zero." Cycle 3: "Keep PR badges small and unobtrusive. Previous performance should remain easy to read at 360px without truncating important information."

#### Work Completed

- **Services** (`training/services.py`): `previous_performance`, `set_text`, `Previous`, `Record`, `set_record_values`, `apply_set`, `records_by_exercise`, `official_records`, `pr_badges`, `estimate_for_display`, `exercise_history`; `session_cards` now attaches each exercise's previous workout and each set's previous text and badges. No model changes; records are never stored.
- **Workout page:** the previous column (`225 × 5 @8`, "—"), wrapping between words; "Last <date>" or "No previous workout" in each card header; a small green "New PR · …" line under rows; a history button on each card opening a bottom sheet (`training:exercise-history`, GET only, loaded with htmx).
- **Badge updates:** the check response re-renders the row and updates the badge line of every other set of that exercise out of band; the autosave response updates the badge lines out of band and contains no inputs, so nothing being typed is replaced. Set removal, Add set, and moves re-render cards, which recompute badges.
- **Exercise detail page:** records with dates (Heaviest, Estimated 1RM to 0.1 lb, Most reps), best weight for 1–12 reps with dates, a note on how the estimate works, and the last 5 workouts. The same partial (`training/partials/exercise_history.html`) is used by the history sheet.

#### Verification Results

- **Tests:** 106 tests, OK (11 new). Besides the TDD tests, regular tests in `training/tests/test_records_ui.py` cover:
  - the workout page: header date, previous text by set (with and without RPE), "No previous workout", "New PR · 5RM, Est. 1RM", and previous values never copied into inputs;
  - the workout page uses the same number of queries with 6 exercises as with 2;
  - the autosave response updates badge lines out of band with no inputs; the check response updates the sibling set's badge line;
  - the history sheet shows records and only the 5 newest workouts, newest first, and is GET only;
  - the detail page: records with dates, "262.5 lb" and "246.7 lb" estimates (0.1 lb display), the 7RM, "—" for missing records, and "No completed workouts yet.";
  - privacy: another user's custom exercise is 404 on the sheet and the detail page, and another user's finished workouts never appear in previous values, history, or records.
- **Checks:** `manage.py check` no issues; `makemigrations --check` no changes; `ruff check` all checks passed; `ruff format --check` 49 files formatted.
- **Browser (headless Chrome):** the interaction harness passed (previous column, check-order badges, badge updates during autosave without touching the focused input, recalculation on uncheck, history sheet open and close with inputs unchanged), and 360 px screenshots of the workout page and the detail page showed no horizontal overflow. A screenshot of the open history sheet was not captured. Details in `docs/verification/phase-6.md`.
- **Manual browser verification by the user (December 4, 2026):** all seven reported checks passed: previous performance; new inputs stay empty; PR badges for improved records; badges recalculate after edits and unchecks; the history sheet opens and closes without losing data; correct official records on the detail page; 360 px with no horizontal scrolling, including the history sheet (which Claude's screenshots had not captured). Two-account privacy was not checked manually; the user accepted it based on the automated tests. No issues were found.
- **Phase 6 status:** complete, approved by the user. Recorded in `docs/verification/phase-6.md` and marked in the implementation plan.

#### Corrections and Changes

- **Estimated 1RM rounding:** avoided by design with exact `Fraction` values (see cycle 2).
- **Cycle 2 test draft:** an unclear assertion replaced before presenting.
- **Previous column wrapping:** changed from `overflow-wrap: anywhere` to `break-word`, so numbers aren't split mid-way.
- **Shared records query:** refactored after cycle 3 (see REFACTOR).
- **History sheet screenshot:** not captured (still animating when the screenshot was taken); recorded as not captured.

#### Next Steps

- Committed and pushed Phase 6 with a clean working tree.
- Wait for the user's approval before beginning Phase 7.

### Session 14: Phase 7 Implementation

**Date:** December 4, 2026

**AI Tool:** Claude Code (`/implement` skill, with `/tdd`)

#### Prompts Used

- `/implement`: "Begin Phase 7: Workout History and Editing from the approved implementation plan. [...] Replace the main History tab placeholder with the user's completed workouts. [...] Implement search by workout name. Implement newest-first and oldest-first sorting. Implement filtering by exercise. Implement pagination with 20 workouts per page. [...] Use explicit Save and Cancel controls for completed workout editing rather than autosave. Stage exercise and set removals until Save, with an Undo option. Ensure Cancel leaves the original workout completely unchanged. [...] Save changes atomically. Require confirmation before deleting a completed workout. [...] Do not implement video uploads yet. Those belong to Phase 8. Present the proposed TDD behaviors, normal tests, and implementation approach for my approval before writing code. [...] Do not begin Phase 8."
- Approval: "I approve all three proposed TDD behaviors, the normal tests, and the implementation approach, including case-insensitive workout name search. Proceed with the following clarifications: [...] Reuse the existing template editor patterns wherever practical. Preserve all typed values and staged removals during structural editing actions. Cancel must leave the original workout completely unchanged. Invalid saves must never partially modify stored data. Validate submitted exercise and set IDs, including duplicate IDs, before applying changes. Preserve existing workout timestamps and completion order for retained checked sets. [...] Prevent saving a completed workout with no checked sets remaining. Allow existing archived exercises to remain editable, but prevent newly adding archived exercises. Ensure all history operations are restricted to the authenticated user's completed workouts. Keep the layout usable at 360px without horizontal scrolling. [...] Leave all video functionality for Phase 8. Proceed with Cycle 1 scaffolding and the RED test only."

- Phase approval: "All seven Phase 7 manual browser verification checks passed. [...] Pagination and cross-account privacy were verified through automated tests rather than additional manual testing. I approve Phase 7 as complete." The user asked to record the results, finalize this session, mark the phase complete, re-run all checks, verify nothing temporary or sensitive is in Git, commit with the message "Add workout history and completed workout editing (phase 7)", push, and confirm a clean, synchronized tree, and not to begin Phase 8 until approved.

#### Approved Decisions

- **Name search added to history:** story 37 names only sort and the exercise filter, but the user asked for name search and PRD §10 lists search for history; it is a case-insensitive partial match on the workout name.
- **History list:** only the user's finished workouts; Newest (default) or Oldest, ties by id; exercise filter through the session–exercise many-to-many field; 20 per page with Previous/Next keeping every parameter; htmx list swap with the URL pushed. Cards show name, date, exercise count, checked set count, and duration (video count in Phase 8).
- **Completed workout page:** date, time range, each exercise with its checked sets; Edit; ⋯ → Delete workout behind a confirmation dialog (POST only). Records and previous performance are computed, so deletions and edits are reflected automatically.
- **Edit mode** (template editor pattern): one form, no autosave. ✕ ticks a hidden "remove" box shown struck through with Undo (no request). Add set, Add exercise, and ↑ ↓ post the whole form and re-render it without saving, keeping typed values, checks, and staged removals. Save Changes validates everything (the existing set rules and messages; name required, ≤ 100) and applies it in one transaction; any error re-renders the form with 422 and writes nothing; blocked if no checked set would remain. Cancel sends no request and asks "Discard changes?" only when something changed.
- **Save rules:** delete marked sets and exercises, unchecked sets, and exercises left without sets; renumber exercises and sets 1..n; keep timestamps; retained checked sets keep their completion order, newly checked sets get the next numbers in display order, so the check counter never goes backwards.
- **Submitted ids:** set and exercise ids must belong to the workout being edited and may not repeat (otherwise 404, nothing changed); newly added exercises must be a built-in or the user's active custom exercise and not a duplicate; exercises already in the workout stay editable if archived later.
- **TDD behaviors:** (1) Save Changes applies every staged edit in one transaction; (2) edit mode never writes anything except a fully valid Save; (3) history is private and limited to finished workouts.

#### TDD Process (actual)

**Cycle 1: Save Changes applies every staged edit** (`training/tests/test_history_edit.py`)

- **Scaffolding:** `EditExerciseForm`/`EditSetForm` formsets (the set form extends `SetFieldForm`); `own_finished_sessions`, `workout_edit_rows`, `flatten_edit_rows`/`nest_edit_rows`, `apply_edit_action` (unsaved add/addset/up/down); the `history-edit` URL and view; `templates/training/history_edit.html` (edit rows, picker, sticky Cancel / Save Changes bar, discard dialog). `save_completed_workout()` was a stub that wrote nothing. The full suite still passed (106 tests).
- **Test:** posts the edit form for a finished workout with: a rename; Back Squat moved to the top; bench set 1 edited (205 × 5 @8), set 2 marked for removal, set 3 unchecked, a new checked set 230 × 2; Barbell Row marked for removal; Deadlift added with a checked set; Overhead Press added with only an empty set. Expects the redirect, the new name, unchanged timestamps, exercises and sets renumbered, kept completion orders (5 and 1) with new ones 6 and 7, the check counter at 7, bench set 1 updated in place, removed rows gone, official records (heaviest bench 230; no Barbell Row records) and the next workout's previous performance (`205 × 5 @8`, `230 × 2`).
- **RED:** `AssertionError: 'Push' != 'Push Day'` at the rename assertion: the form parsed and redirected, but nothing was saved.
- **Cycle 1 approval:** "I approve the Cycle 1 RED test as written. Proceed with the GREEN implementation. Ensure that: All completed workout changes are applied within a single atomic transaction. Existing retained sets are updated in place rather than unnecessarily deleted and recreated. Original workout start and finish timestamps remain unchanged. Retained checked sets preserve their completion order. Newly checked sets receive new completion order numbers without reusing old numbers. [...] Marked removals, unchecked sets, and empty exercises are removed only after a successful Save. [...] Existing workout templates remain unchanged."
- **GREEN:** `save_completed_workout()` (one `transaction.atomic`) keeps the rows not marked for removal and, within them, the sets that are checked and not marked; it deletes every other set of the workout and every exercise left without sets; updates kept exercises and sets **in place** (new ones created) with positions 1..n; keeps each stored set's completion order and gives newly checked sets `check_counter + 1, + 2, …` in display order; then saves the name and counter only (`update_fields`), so the start and finish times are never written. Templates are never read or written. The Cycle 1 test passed; full suite **107 tests OK**.

**Cycle 2: Edit mode writes nothing except a fully valid Save** (`training/tests/test_history_edit.py`)

- **Test:** snapshots every stored workout, exercise row, set, template, and template row. Opening edit mode, the picker, and the unsaved actions (add set, add exercise, up, down) must return 200 with the snapshot unchanged. Seventeen invalid saves must each be refused with the snapshot unchanged: 422 for an invalid weight, reps 0, RPE 7.3, a checked set without reps, a blank name, every set unchecked or every exercise removed ("Delete the workout instead."), a duplicate exercise ("already in this workout"), and a newly added archived, other user's, or unknown exercise; 404 for a set from another workout, a repeated set id, a stored set moved under another exercise, an exercise row from another workout, a repeated exercise row id, and a stored row whose exercise was swapped. Finally, an exercise archived after the workout stays editable: a valid save succeeds.
- **Mechanical test fixes before presenting:** the template row fixture needed `rep_min`/`rep_max`; the first run cascaded (a wrongly accepted "every set unchecked" save deleted the workout, so later cases crashed), so the form is built once and each attempt runs in a savepoint that is rolled back. The client returns 500 responses instead of raising, so a crash fails on the status assertion.
- **RED:** 13 sub-test failures, all on assertions: `500 != 422` (checked without reps, duplicate exercise), `302 != 422` (every set unchecked, every exercise removed, archived, other user's, and unknown exercise), `500 != 404` (set and exercise row from another workout), `302 != 404` (repeated set id, set moved, repeated row id, swapped exercise). Already passing from the scaffolding and existing `SetFieldForm`/`WorkoutNameForm` rules: the read-only requests and actions, invalid weight, reps 0, RPE 7.3, blank name, and the archived-but-existing save.
- **Cycle 2 approval:** "I approve Cycle 1 GREEN and the Cycle 2 RED test as written. Proceed with the Cycle 2 GREEN implementation. Ensure that: All submitted data is validated before any database changes are applied. [...] Submitted exercise and set IDs belong to the correct workout and exercise row. Repeated, manipulated, or unauthorized row IDs return 404 without modifying data. [...] Existing archived exercises remain editable. Invalid submissions preserve typed values and staged removals so users can correct errors. [...] Verify that Session 14 appears only once."
- **GREEN:** `EditSetForm.clean()` refuses a checked set (not marked for removal) without weight or reps, with the same message as the workout page's ✓ (`CHECK_NEEDS_VALUES`, now shared). `check_edit_rows()` runs inside `save_completed_workout()` before any write: exercise row and set ids must be this workout's, unrepeated, and a stored set must stay under its own exercise row, and a stored row's exercise can't change (`UnknownRow` → 404); a newly added exercise must be in `picker_exercises()` (built-in or the user's own, not archived) or "This exercise can’t be added."; a duplicate gives "{name} is already in this workout." (checked after the add rule, so no other user's exercise name can appear); and at least one checked set must remain ("No checked sets would remain. Delete the workout instead."). Refusals re-render the bound form with 422. The Cycle 2 test passed; full suite **108 tests OK**.
- **Edge case fixed after GREEN:** the duplicate check looked up the exercise name before the "can be added" check, so the same unknown exercise id sent twice would have crashed; the order was swapped. Full suite re-run: 108 tests OK.
- **Normal test added:** `test_refused_save_shows_typed_values_and_staged_removals` (an invalid weight, a typed weight, a renamed workout, a staged set removal and exercise removal all come back in the 422 form with the weight error). The first run failed only because the test guessed the error text; it now uses the existing `WEIGHT_ERROR`. Full suite **109 tests OK**.
- **Session 14 check:** `### Session 14` appears once in `PROMPTS.md`, and each cycle heading once.

**Cycle 3: History is private and limited to finished workouts** (`training/tests/test_history_access.py`)

- **Scaffolding:** `HistoryFilterForm` (q, sort newest/oldest, exercise from a given queryset; invalid values ignored, as in the library); the `history` view (filters, 20 per page, htmx `#results` partial) and template (search, exercise and sort selects, cards with name, date, exercise and set counts, duration, Previous/Next); a `duration` template filter; the `history-delete` URL and POST-only view; the workout page's ⋯ → Delete workout dialog and Edit button. Stubs: `history_exercises()` and `history_sessions()` return nothing, `delete_completed_workout()` does nothing. Full suite still 109 tests OK.
- **Test:** Alice has a finished "Alice Push" and an active "Alice Active"; Bob has a finished "Bob Secret" with his custom "Bob Press". The History tab (plain, searched for "Secret", and filtered by Bob Press) never shows Bob's workout or exercise or Alice's active workout; Alice's workout is shown plain, searched for "alice", and filtered by Bench. For Bob's finished workout and Alice's active one, the detail page, edit page, picker, an unsaved action, Save, and Delete each return 404 with nothing changed. Alice's own workout page opens; Delete needs POST (GET is 405) and removes the workout with its exercises and sets, leaving the others.
- **Mechanical test fixes before presenting:** the 404 requests were lambdas (Ruff B023) and became plain request tuples; the own-workout list checks were put in sub-tests so the first failure doesn't hide the rest.
- **RED:** 4 failures, all on assertions: `Couldn't find 'Alice Push'` for the plain, searched, and filtered list, and `True is not false` (the workout still exists after Delete). Already passing from the scaffolding: all 12 cross-user and active-workout 404 cases and the hidden other-user data.
- **Cycle 3 approval:** "I approve Cycle 2 GREEN and the Cycle 3 RED test as written. Proceed with Cycle 3 GREEN. Ensure that: History displays only the authenticated user's completed workouts. [...] Exercise filter options never expose another user's private exercises. Workout card counts remain accurate when filtering by exercise. Sorting is deterministic when workout timestamps are identical. Deleting a completed workout requires POST and a confirmation dialog in the interface. Deleting a workout removes its associated sets and exercise rows without deleting exercise library entries or workout templates. [...] Database queries remain reasonably efficient." After GREEN: normal tests, all checks, headless-browser verification at 360 px, document, clean up the temporary data.
- **GREEN:** `history_exercises()` lists built-in and own exercises used in the user's finished workouts; `history_sessions()` filters the user's finished workouts by name (`icontains`) and by exercise through the many-to-many field (as a subquery, so the card counts still cover the whole workout), annotates the exercise count and checked-set count, and orders by start time with id as the tiebreak; `delete_completed_workout()` deletes the workout in a transaction (exercise rows and sets cascade; exercises and templates untouched). The Cycle 3 test passed; full suite **110 tests OK**.

#### Work Completed

- **History tab:** search, exercise filter, Newest/Oldest sort, 20 per page with Previous/Next keeping every parameter, htmx list swap with the URL pushed; cards with name, date, exercise count, checked-set count, and duration (`duration` filter). A fixed number of queries per page (tested).
- **Completed workout page:** date and time range, sets (`225 × 5 @8`), Edit, ⋯ → Delete workout with a confirmation dialog (POST only).
- **Edit mode** (`templates/training/history_edit.html`): one form, the workout-page card layout without the previous column or video controls, a ✓ checkbox per set, ✕ that stages a removal (struck through, Undo), Add set / Add exercise (picker with "Already added", no archived) / ↑ ↓ as unsaved actions that keep everything typed, a Cancel / Save Changes bar, and "Discard changes?" only when something changed.
- **Normal tests** (`training/tests/test_history.py`, 13): sort, search, ties, invalid parameters ignored; filter with whole-workout counts and duration; filter options (own finished workouts only); 20 per page with parameters kept; htmx partial and `Vary`; empty states; query count; detail page and delete dialog; delete updates records and previous performance but not exercises, templates, or the active workout; edit-page markup; unsaved actions keep values and marks, crafted actions ignored; picker; account deletion after an edit. Plus `test_refused_save_shows_typed_values_and_staged_removals`.

#### Verification Results

- **Automated (actual):** 123 tests OK; `check` no issues; `makemigrations --check` no changes; `ruff check` all passed; `ruff format --check` 52 files formatted.
- **Headless Chrome (actual):** every interaction check passed (history list sort, pages, filter, search via htmx; staged removal, Undo, Add set, reorder, picker keeping typed values and marks; Cancel asking only when changed; invalid and no-checked-sets saves refused with values kept; Save applied; delete confirmed and records updated). 360 px screenshots: every page ≤ 360 px wide. Details in `docs/verification/phase-7.md`.
- **Manual (user, December 4, 2026):** all seven checks passed: history, search, sorting, and exercise filtering; editing, staged removals, Undo, and Cancel preserving data; a successful save; invalid values and the no-checked-sets save refused; Cancel without changes returning directly; delete confirmation with records and previous performance updating; the 360 px layout with readable filters, no horizontal scrolling, and the fixed Save Changes bar. Pagination and two-account privacy were covered by automated tests rather than manually verified. No issues found.

#### Corrections and Changes

- **History filters at 360 px:** the sort select collapsed to its arrow; both selects now share the row.
- **Save bar:** `position: sticky` never stuck because `.st-main` has `overflow-x: hidden` (the harness only checked the computed position; the scrolled screenshot showed the bar behind the tab bar). It is now fixed just above the 68 px tab bar, with bottom padding on the form; re-captured and confirmed.
- **Cancel prompt:** unsaved actions and refused saves now mark the form as changed, so Cancel asks first.
- **Harness setup:** the first setup run through the interactive shell created only part of the data; the throwaway account was deleted and the script re-run with `shell -c`. The first screenshot attempt ran before the page's fetches finished, so the final screenshots used static snapshots rendered by Django's test client.
- Test-only corrections are listed in `docs/verification/phase-7.md`.

#### Next Steps

- Phase 7 approved by the user; marked complete in the plan, committed, and pushed.
- Wait for the user's approval before beginning Phase 8.

### Session 15: Phase 8 Implementation

**Date:** December 4, 2026

**AI Tool:** Claude Code (`/implement` skill, with `/tdd`)

#### Prompts Used

- `/implement`: "Begin Phase 8: Private Video Uploads from the approved StrengthTrack implementation plan. [...] Allow one optional video per individual workout set. Support MP4 and MOV files up to 100 MB (100 × 1024 × 1024 bytes). Validate file size and file format on the server. Do not trust the filename extension or browser-provided content type alone. [...] Support HTTP Range requests for video playback and seeking. [...] Ensure file cleanup respects successful database transactions and does not cause data loss when a transaction fails. Display the video count on history cards as specified in the PRD. [...] Present your proposed TDD behaviors, normal tests, file storage approach, transaction-safe cleanup strategy, and implementation approach for my approval before writing code. [...] Do not commit, push, or begin Phase 9 until I approve the completed phase."
- Approval: "I approve all three proposed TDD behaviors, the normal tests, the storage and cleanup strategy, and the implementation approach, including showing the video count only when it is above zero. Proceed with these clarifications: [...] Reject empty files and validate the ftyp box structure and supported format brands rather than relying solely on the presence of the four ftyp characters. Document that header validation does not guarantee codec compatibility or complete video integrity. Ensure video playback is streamed rather than loading the entire file into memory. Use Cache-Control: private, no-store and X-Content-Type-Options: nosniff for private video responses. Validate ownership and session/set relationships on every video endpoint. Ensure rejected uploads never replace or delete existing videos. Account for concurrent uploads, replacement, removal, and workout completion so that files are not orphaned or incorrectly deleted. Ensure newly written files are cleaned up if the database update or transaction fails. Document any unavoidable filesystem/database consistency limitations. Ensure staged video removals survive unsaved structural editing actions and invalid saves. Cancel must preserve existing video attachments. Prevent duplicate upload submissions and provide simple uploading feedback. Ensure video upload responses do not overwrite workout values that the user is currently typing. [...] Document browser-dependent MOV playback limitations rather than adding video conversion. [...] Proceed with Cycle 1 scaffolding and the RED test only."

#### Approved Decisions

- **Storage:** Django's default `FileSystemStorage` in `private_media/` (`MEDIA_ROOT`, git-ignored); files named `videos/<uuid4>.mp4|.mov` (the user's filename is never used); no media URL route, `.url` never used; served only by the ownership-checked playback view. One optional video per set (`SessionSet.video`, migration 0009).
- **Validation (server, Django form):** extension `.mp4`/`.mov`; not empty; size ≤ 104,857,600 bytes, checked before reading; the `ftyp` box at offset 4 with a sane size (at least 16 bytes and within the file) and a supported video brand (major or compatible). Content type comes from the stored extension, never the browser. Header validation does not guarantee codec compatibility or a complete, playable file (to be documented).
- **Playback:** login and ownership required (404 otherwise, login redirect when logged out); single byte ranges → 206 with `Content-Range`, unsatisfiable → 416 with `bytes */size`, otherwise 200; streamed from disk, never read whole into memory; `Accept-Ranges: bytes`, `Cache-Control: private, no-store`, `X-Content-Type-Options: nosniff`.
- **Cleanup:** file deletions run only after commit (`transaction.on_commit`); one `post_delete` signal on `SessionSet` covers every set deletion, including cascades and account deletion; replace and remove delete the old file after commit; a newly written file is deleted at once if the database update fails or the set is gone; Cancel and refused saves or uploads touch no files.
- **Interface:** a video bottom sheet per set. Active workout: attach, play, replace, remove (confirmation). Completed workout page: play, or attach to a set without a video (saves immediately). Edit mode: "Remove video" staged with Undo, applied on Save Changes, kept on Cancel and across unsaved actions and refused saves. The video button shows whether a video is attached; uploads are outside the autosave queue, can't be submitted twice, show "Uploading…", and never replace the set's inputs. History cards show the video count only when above zero. A set with a video needs confirmation to be removed; the finish dialog mentions videos on unchecked sets.
- **TDD behaviors:** (1) uploads are validated on the server and stored privately; (2) playback is private and supports byte ranges; (3) files are deleted only after a successful commit on every deletion path, and kept otherwise.

#### TDD Process (actual)

**Cycle 1: Uploads are validated on the server and stored privately** (`training/tests/test_video_upload.py`)

- **Scaffolding:** `SessionSet.video` (`FileField`, `upload_to="videos/"`, blank) and migration `0009_session_set_video`; `VideoForm` with a plain `FileField` and the message constants (`MAX_VIDEO_BYTES`, `VIDEO_FORMAT_ERROR`, `VIDEO_SIZE_ERROR`); `own_set()` (the user's set in the given session); `attach_video()` as a stub that writes nothing; the `set-video-upload` URL and view (422 with the sheet on errors); a minimal `partials/video_sheet.html`. Full suite still 123 tests OK.
- **Test:** with a temporary `MEDIA_ROOT`, a valid MP4 ("My Lift.MP4") and MOV ("clip.mov") upload to two sets must be stored as `videos/<32 hex>.mp4` and `.mov` with the exact bytes and without the original names. Then nine refused uploads to the set that already has a video (`.txt` extension, no extension, text renamed `.mp4`, unknown brand, audio-only `M4A ` brand, a box smaller than 16 bytes, a box larger than the file, a cut-off header, an empty file) must each return 422 with the right message, write nothing, and leave the existing video in place. A file reporting one byte over 100 MB is refused by the form with "Video must be 100 MB or smaller." without being read; exactly 104,857,600 bytes is accepted; a POST with no file is 422.
- **RED:** `AssertionError: Regex didn't match: '^videos/[0-9a-f]{32}\.mp4$' not found in ''`: the valid upload was accepted but the stub stored nothing.
- **Cycle 1 approval:** "I approve the Cycle 1 RED test as written. Proceed with the Cycle 1 GREEN implementation. Ensure that: [...] Uppercase file extensions are accepted and normalized. File size is checked before reading the header. Header validation uses bounded reads and validates the ftyp box structure and supported brands. The uploaded file's read position is reset before saving so the original bytes are preserved. [...] Newly written files are cleaned up if the database update fails. Replacement files are deleted only after a successful database commit. Concurrent changes cannot cause an upload to overwrite a newer attachment or bypass completed-workout restrictions. [...] Verify that the session heading and prompt entries are not duplicated."
- **GREEN:** `VideoForm.clean_video()` checks, in order: the extension (`.mp4`/`.mov`, case-insensitive), the size (from the upload's reported size, before any byte is read), then a bounded 64-byte header read (`has_video_header()`: at least 16 bytes, `ftyp` at offset 4, a box size of at least 16 and no larger than the file, and a supported video brand among the major and compatible brands; audio-only brands are refused), resetting the read position before and after. Django's `FileField` refuses empty files. `attach_video()` refuses to replace a completed workout's video (edit mode is the way), writes the file as `videos/<uuid4 hex><lowercase ext>`, then switches the row with a conditional update that only matches if the set still holds the video the request started from (and, when replacing, the workout is still active); if nothing matches or the update fails, the new file is deleted at once and a message is returned ("This set changed while uploading. Please try again."). A replaced file is deleted with `transaction.on_commit`. The Cycle 1 test passed; full suite **124 tests OK**.
- **Session 15 check:** the heading appears once and no line in the session is repeated.

**Cycle 2: Playback is private and supports byte ranges** (`training/tests/test_video_playback.py`)

- **Scaffolding:** the `set-video` URL (`sessions/<session_pk>/sets/<set_pk>/video/`, GET only) and view, which already looks up the user's own set in that session and returns 404 when it has no video; `stream_video()` is a stub returning an empty 200 response. Full suite still 124 tests OK.
- **Test:** with a temporary `MEDIA_ROOT` and a known 1,000-byte MP4 and a MOV attached to Alice's sets. **Whole file:** 200, streamed, the exact bytes, `video/mp4` (MOV: `video/quicktime`), `Content-Length: 1000`, `Accept-Ranges: bytes`, `Cache-Control: private, no-store`, `X-Content-Type-Options: nosniff`. **Ranges:** `bytes=0-99`, `900-`, `-50`, `990-5000` (clamped), `5-5` → 206, streamed, the right `Content-Range`, length, and bytes. **Unsatisfiable:** `bytes=1000-`, `-0`, `500-100` → 416 with `bytes */1000`. **Ignored:** multi-range, another unit, and malformed ranges → the whole file, 200. **Privacy:** a set without a video, a mismatched session, and an unknown set → 404; `/private_media/…`, `/media/…`, and `/videos/…` → 404; Bob → 404 (with or without a range); logged out → redirect to login.
- **Mechanical test fixes before presenting:** each section runs in a sub-test so the first failure doesn't hide the rest; the body helper asserts the response is streamed before reading it (the stub's non-streamed response raised `AttributeError` instead of failing).
- **RED:** 12 sub-test failures, all on assertions: `whole file` (`False is not true`: not streamed), five ranges `200 != 206`, three unsatisfiable ranges `200 != 416`, three ignored ranges `response is not streamed`. Already passing from the scaffolding: the privacy section (404s and the login redirect).
- **Cycle 2 approval:** "I approve Cycle 1 GREEN and the Cycle 2 RED test as written. Proceed with Cycle 2 GREEN. Ensure that: Full and partial video responses stream from disk without loading the entire file into memory. [...] File handles are properly closed when streaming completes or the connection closes. Missing physical video files return 404 rather than a server error. [...] No publicly accessible media routes are introduced."
- **GREEN:** `stream_video()` opens the file through the storage (a missing file → 404). With no single `bytes=` range it returns a `FileResponse` (200, streamed in blocks). A single range is parsed with `^bytes=(\d*)-(\d*)$`: first–last (the end clamped to the file), open-ended, or suffix; an unsatisfiable range closes the file and returns 416 with `bytes */size`; otherwise a `StreamingHttpResponse` (206) over `FileRange`, which reads 64 KB chunks up to the range length and whose `close()` (called by Django when the response closes, finished or not) closes the file. Content type from the stored extension (`video/mp4`, `video/quicktime`). Every response gets `Accept-Ranges: bytes`, `Cache-Control: private, no-store`, `X-Content-Type-Options: nosniff`. The Cycle 2 test passed.
- **Normal tests added:** a video missing on disk gives 404 for whole and range requests; `FileRange` closes the file when the response is closed before streaming starts and part-way through. (A first draft of the close test inspected Django internals and failed with `AttributeError`; it was replaced by a direct `FileRange` test before running the suite.) Full suite **127 tests OK**.

**Cycle 3: Files are deleted only after a successful commit, on every deletion path, and kept otherwise** (`training/tests/test_video_cleanup.py`)

- **Scaffolding:** `remove_video()` is a stub that does nothing; `EditSetForm.remove_video` and the edit rows carry a "remove video" mark (the save ignores it for now); no deletion signal. The test helper `edit_post` also posts `remove_video`. Full suite still 127 tests OK.
- **Test:** one scenario with a temporary `MEDIA_ROOT` and `captureOnCommitCallbacks(execute=True)`. **Deleted after commit:** replace (old file), remove, removing a set, finishing (only unchecked sets' videos), discard, Save Changes (a marked video, with its set kept, and a removed set's video), deleting a completed workout, and deleting the account. **Kept:** a deletion rolled back in a transaction; a failed database update during upload (the new file is removed, the old kept); a stale replace or remove after another change (`SessionError`, newer video kept, nothing orphaned); a replace attempted after the workout was finished; the edit page itself, an unsaved action, and a refused save with a set and a video marked; the other workout's videos; and Bob's video. Finally, only Bob's file remains on disk (nothing orphaned).
- **Change before presenting:** a one-item loop in the stale section was replaced by a direct call (same assertions).
- **RED:** 9 failures, all on assertions: remove, set removal, finish, discard, Save Changes, workout delete, and account deletion (`True is not false`: the file still exists); the stale remove (`SessionError not raised`); and the final orphan check (`Lists differ`: leftover files). Already passing: replace (Cycle 1), rollback, the failed database update, the replace after finishing, and the edit-mode keep cases.
- **Cycle 3 approval:** "I approve Cycle 2 GREEN and the Cycle 3 RED test as written. Proceed with Cycle 3 GREEN. Ensure that: All existing video file deletions occur only after successful database commits. The SessionSet post_delete signal covers all applicable cascading deletion paths. Removing a video from an active workout uses a conditional update and cannot remove a newer attachment. [...] File deletion failures are handled appropriately without incorrectly reporting that a committed database operation was rolled back. I accept the documented filesystem/database consistency limitation for this local application. Document it clearly without adding unnecessary infrastructure. [...] Do not claim actual MOV playback or physical iPhone testing unless performed. Do not commit, push, or begin Phase 9 until I approve the completed phase."
- **GREEN:** a `post_delete` receiver on `SessionSet` (`training/signals.py`, registered in `TrainingConfig.ready()`) schedules the set's file for deletion after commit; because a receiver exists, Django sends the signal for every cascaded set (remove set, finish, discard, Save Changes, workout delete, account deletion). `delete_video_file_on_commit()` uses `transaction.on_commit(..., robust=True)`, and the deletion itself catches and logs `OSError`, so a file that can't be deleted never turns a committed change into an error. `remove_video()` is atomic and clears the video with a conditional update that only matches the video the request saw, on an active workout; otherwise "This video was changed in the meantime. Please try again.". `save_completed_workout()` clears a marked set's video and schedules its file after commit. The Cycle 3 test passed; full suite **128 tests OK**.

#### Work Completed

- **Video sheet** (`templates/training/partials/video_sheet.html`, `video_offcanvas.html`): a bottom sheet per set, loaded by htmx (`set-video-sheet`). It shows the exercise and set, the player (`<video controls playsinline preload="metadata">` on the private playback URL), a note on MOV playback, the upload form (`hx-encoding="multipart/form-data"`, `accept=".mp4,.mov,video/mp4,video/quicktime"`, `hx-disabled-elt` plus `hx-sync="this:drop"` against double submits, "Uploading…" while the request runs), and in an active workout "Remove video" with an inline "Delete this video?" confirmation (`set-video-remove`, POST). A completed workout's sheet only plays, or attaches when the set has no video, and points to Edit for replacing or removing. Closing the sheet clears it, which stops playback.
- **Responses touch only the sheet and the set's video button** (out of band, `#video-btn-<pk>`), never the set row's inputs; the upload form is outside the workout page's autosave queue.
- **Video button:** outlined without a video ("Add video for set N"), filled light (never green) with one ("Watch video for set N"). On the workout page it replaces the disabled placeholder; the completed workout page now lists one row per set with its button.
- **Edit mode:** a "Remove video" line under each set that has a video; marking it strikes it through with Undo, and it is applied only by Save Changes.
- **Rules:** a set with only a video counts as recorded work, so removing it asks first ("has recorded values or a video"); the finish dialog says "Unchecked sets (and any videos on them) will be discarded."; replacing or removing a completed workout's video through the sheet endpoints is refused with 422 and a message pointing to edit mode; history cards add "· N video(s)" only when above zero (`video_count` annotation).
- **Normal tests** (`training/tests/test_video_ui.py`, 10): button state and sheet markup; upload and remove responses contain only the sheet and the out-of-band button; a video-only set needs confirmation to be removed; every video endpoint is 404 for another user's set and for a set addressed through another session, and 405 for the wrong method; the completed page attaches or plays only; completed replace and remove are refused and keep the file; staged video removal survives an unsaved action and a refused save; history video counts (shown only when above zero, whole-workout counts when filtering); a failed file deletion is logged and the committed removal stands. The Phase 4 finish test now expects the new dialog wording.

#### Verification Results

- **Automated (actual):** 138 tests OK; `check` no issues; `makemigrations --check` no changes; `ruff check` all passed; `ruff format --check` 57 files formatted.
- **Headless Chrome (actual):** 28 of 28 interaction checks passed with a real playable H.264 MP4 recorded in the browser (`MediaRecorder`, `avc1.42E01E`, `isom` brand, about 4 s, 185 KB), against the dev server as a temporary account: upload (button disabled and "Uploading…" during a 30 MB upload, one request for a double submit), playback, seeking to 2.00 s through 206 responses, replace, a text file renamed `.mp4` refused with the old video kept, remove with confirmation, the sheet clearing on close; a half-typed reps value kept through the upload, and autosave still showing "Saved" afterwards; attach and play on the completed workout page with no replace or remove offered; in edit mode, the staged removal kept through + Add set, a refused save (422), and Cancel's prompt, the file still served until Save Changes, and 404 after it. Finishing a workout (service call) deleted the unchecked set's file and kept the checked set's. 360 px screenshots of seven screens: all exactly 360 px wide. Details in `docs/verification/phase-8.md`.
- **Not verified:** MOV playback in a browser and any physical iPhone or Android testing.
- **Manual (user, December 4, 2026):** "All seven Phase 8 manual browser verification checks passed. I approve the completed phase." Recorded as passed: attach with "Uploading…" and typed values kept; play and seek; invalid file refused and replace; remove with confirmation; finish discarding the unchecked set's video and the History video count; the completed workout's play-only sheet and edit-mode video removal (Undo, Cancel keeps, Save Changes removes); the 360 px layout. Two-account privacy, server-side validation, and file cleanup on every deletion path are covered by automated tests rather than manual checks. MOV playback and physical phones were not verified. No issues found.

#### Corrections and Changes

- **Upload double submit and busy state (found in the harness):** the first run reported the busy state as missing because it checked too early on a small, fast upload; with a 30 MB file and continuous polling, the disabled button and "Uploading…" were seen. `hx-sync="this:drop"` was added so a second submit while one is running is dropped; the server log shows one upload request per double submit.
- **Harness setup, not app bugs:** the 422 error wasn't shown in the first run because the harness page lacked the app's `htmx-config` (422 is swapped by that config); added, it passed. A finish check first left the unchecked set's file on disk because my own setup script still held that file open, which blocks deletion on Windows (the failure was logged, as designed); a clean re-run deleted it. A relaunch while the previous headless Chrome still held its profile was stopped and re-run with a new profile.
- **Messages:** the stale-change message is now "This video was changed in the meantime. Please try again." (it is shared by upload and remove); remove on a completed workout gets its own message.
- **Dev database:** the existing local database needed `migrate` for `0009_session_set_video` before the harness could run.

#### Next Steps

- Phase 8 approved by the user; marked complete in the plan, committed, and pushed.
- Do not begin Phase 9 until the user explicitly approves it.

### Session 16: Phase 9 Final Integration, Security Review, and Release Verification

**Date:** December 4, 2026

**AI Tool:** Claude Code (with `/tdd` for the demo-data command)

#### Prompts Used

- Phase 9 request: "Begin Phase 9 of StrengthTrack: Final Integration, Security Review, and Release Verification. [...] The goal is to prepare the existing application for final CIDM 3312 submission, not expand its scope. [...] Requirements audit [...] Integration and security review [...] Demo data [...] Do not modify or delete my existing personal workout data. [...] Complete README.md [...] Verify installation and operation from a fresh checkout in a separate temporary directory. [...] Identify documented examples of significant user redirection and corrections made following manual verification. Do not write REFLECTION.md on my behalf. [...] First inspect the existing project and present your proposed Phase 9 approach, including any gaps you identify and how you intend to address them. Wait for my approval before modifying code."
- Approval with adjustments: "I approve the Phase 9 proposal with the following adjustments: 1. Keep DEBUG enabled by default for local development, but restrict default ALLOWED_HOSTS to localhost and 127.0.0.1. Document how to explicitly configure LAN access if needed. Use localhost for the standard README setup. 2. Keep the demo account in my local database after verification. Make seed_demo repeatable and safe. Do not silently delete an existing account solely because its email matches the demo email. Ensure existing personal data is protected. 3. Skip physical-phone and iPhone MOV playback testing for now. Clearly document these as not verified. [...] 4. Correct any overly broad video compatibility claims in the interface. Playback depends on the browser and codec. [...] 6. Accurately distinguish a temporary checkout containing uncommitted Phase 9 changes from the final fresh GitHub clone after pushing. [...] Begin the demo-data TDD cycle and stop after presenting the RED test results for my approval."

#### Review Findings (before any change)

- No missing user stories were found in the preliminary review; the full story-by-story audit is part of this phase.
- Gaps: no `README.md`; no demo-data command (FR-9); no end-to-end integration test or URL-walking cross-user test; `DEBUG` on with `ALLOWED_HOSTS = "*"` by default (debug pages reachable on the LAN); `check --deploy` warnings W004, W008, W009, W012, W016 (and W018 with debug on), expected for local use; physical-phone, iPhone video, MOV playback, and most two-account privacy checks were never manually verified; no story coverage checklist; user redirections and corrections not yet indexed.

#### Approved Decisions

- `ALLOWED_HOSTS` defaults to `localhost,127.0.0.1`; LAN access is opt-in through `DJANGO_ALLOWED_HOSTS` (documented). `DEBUG` stays on by default for local development.
- `seed_demo` creates or refreshes `demo@strengthtrack.test`. An existing account with that email counts as the demo account only if its password is still the published demo password; otherwise the command refuses and changes nothing. A rerun keeps the demo user and replaces only its training data. The demo account is kept in the user's local database after verification.
- Physical-phone and MOV playback testing are skipped and documented as not verified. The video sheet's compatibility note is to be made accurate (playback depends on the browser and codec).
- **TDD behavior:** (1) the demo-data command is repeatable and never touches other accounts. Integration flows and the URL-walking ownership test are normal tests (they cover existing behavior).

#### TDD Process (actual)

**Cycle 1: `seed_demo` is repeatable and never touches other accounts** (`training/tests/test_demo_data.py`)

- **Scaffolding:** `training/management/commands/seed_demo.py` with `DEMO_EMAIL`, `DEMO_PASSWORD`, and a `handle()` that does nothing. Full suite otherwise unchanged (138 tests OK before the new test).
- **Test:** with a temporary `MEDIA_ROOT`, Alice has a template, a custom exercise, and a finished workout with a video. (1) An account that uses the demo email with its own password and a template → `CommandError`, its password and data unchanged. (2) First run (after that account is removed) → the output shows the demo email and password; the demo user can log in; templates Push, Pull, Legs with at least 3 exercises each; at least 10 finished workouts over at least 21 days, all in the past, each with checked sets; no active workout; no videos; a workout started from Push has previous performance for every exercise; bench press has official records. (3) Second run, after the demo user started a workout, checked a set, and attached a video → same demo user id, the same counts of templates, custom exercises, workouts, and sets, the demo's video file deleted, login still works. Finally Alice's data and video are unchanged, and her file is the only one on disk.
- **Mechanical fix before presenting:** the second-run section used the first run's workout and raised `UnboundLocalError` when the first run had produced nothing; it now asserts that first (`active` starts as `None`).
- **RED:** 3 sub-test failures, all on assertions: `CommandError not raised` (the refusal), `'demo@strengthtrack.test' not found in ''` (the first run), and `unexpectedly None : the first run produced no demo account` (the second run). Alice's checks pass (the stub touches nothing). Full suite: 139 tests, 3 failures, all in this test.
- **RED approval and an added safeguard:** "I approve the RED results. Proceed with GREEN. One additional safeguard: make a normal seed_demo rerun non-destructive when the demo account already exists. Require an explicit --reset option to replace its existing training data, and retain the password verification safeguard. Update the test expectations accordingly and document this decision. Keep the implementation simple and do not modify any personal account or workout data. After the demo-data tests pass, continue with the remaining approved Phase 9 integration tests, security review, README, temporary checkout verification, and headless browser verification. [...] Stop when the final 5–10 minute manual browser verification checklist is ready."
- **Test change for the new safeguard (approved by the user):** the refusal is checked with and without `--reset`; a plain rerun must print a `--reset` hint and change nothing (the demo user's active workout, checked set, and video kept); `--reset` then refreshes only the demo account (same counts, its video file deleted).
- **GREEN:** `seed_demo` looks up the demo email; if the account exists but its password isn't the demo password, it raises `CommandError` and changes nothing. Without `--reset` an existing demo account is left unchanged. Otherwise, in one transaction, it creates the account (or, with `--reset`, deletes the demo user's workouts, templates, and custom exercises; set videos are removed after commit by the existing signal) and builds three templates (Push, Pull, Legs; 5 built-in exercises each) and 12 finished workouts over four weeks (Push/Pull/Legs every other day, the last two days ago) through the existing services (start, autosave, check, rename, finish), with weekly weight increases, descending reps, RPE 8.5 on the last set, and one renamed workout ("Legs (short on time)"), then dates them. **Mechanical test fix during GREEN:** the first-run snapshot was taken after the test started a workout (13 vs 12 workouts); it is now taken before. The test passed; full suite **139 tests OK**.

#### Work Completed

- **Integration tests** (`training/tests/test_integration.py`, 4): the full cycle through HTTP (register → template → log → finish → previous performance and PR → History filter and search → edit → delete with records updating); a URL-list completeness check; a walk over all 27 id-taking routes (another user's objects → 404, including cross-session row ids and video endpoints, owner data and file unchanged); logged-out requests → login.
- **Settings:** `ALLOWED_HOSTS` defaults to `localhost,127.0.0.1`, with LAN access opt-in through `DJANGO_ALLOWED_HOSTS`; `DEBUG` unchanged (on for local development).
- **Wording:** the video sheet no longer claims what iPhone Safari plays ("If the video doesn’t play, your browser may not support its format or codec (for example, some MOV files)."); the upload error no longer promises support for phone or camera videos ("This file isn’t a supported video. Please upload an MP4 or MOV file.").
- **README.md:** purpose, features, technology, PowerShell setup with localhost, demo data (`--reset`), administrator account, configuration variables, optional LAN access, tests and checks, project structure, links to every project document and all nine verification records, and known limitations. `REFLECTION.md` was not created.
- **Security review, requirements audit, story coverage, and the index of user redirections and post-verification corrections:** recorded in `docs/verification/phase-9.md`.

#### Verification Results

- **Automated (actual):** 143 tests OK; `check` no issues; `makemigrations --check` no changes; `ruff check` all passed; `ruff format --check` 62 files formatted. `check --deploy`: W004, W008, W009, W012, W016, W018, expected for local use.
- **Temporary checkout (actual; not a GitHub clone):** the local repository at `8708c76` plus the uncommitted Phase 9 changes, in a separate folder with no database, media, or virtual environment. The README steps worked as written (`uv sync`, `migrate`, `seed_demo`, a second `seed_demo` left the account unchanged, `runserver`, demo login with templates and History showing); an unlisted host got 400 and an opted-in LAN address 200; 143 tests and all checks passed there.
- **Fresh GitHub clone:** not run yet (after approval and push).
- **Headless Chrome (actual):** the integrated run passed: demo login and Workout tab; start Push with previous performance, autosave, and a "New PR" badge; a real MP4 attached, played, and seeked; finish; History count, filter, and search; edit and save; library search and the new record on the exercise detail; the owner's video 206 with `private, no-store`; POST logout; a second account got 404 on the demo's workout, completed page, edit page, video, and video sheet, and saw an empty History. Widths: 10 screens at 360, 390, and 430 px all fit (no horizontal scrolling).
- **Not verified:** physical phones, iPhone video upload, and MOV playback (skipped at the user's direction).

#### Corrections and Changes

- `ALLOWED_HOSTS` default narrowed (user decision); video wording narrowed (user request).
- Test-only fixes (two in the demo test, three in the integration test drafts) and a README records-list correction; details in `docs/verification/phase-9.md`.
- **Harness method:** the app's `X-Frame-Options: DENY` and `Cross-Origin-Opener-Policy: same-origin` blocked a frame-based and then a pop-up-based harness (both confirmed as working protections); the run used imported page markup instead. Headless Chrome's 500 px minimum width moved the width checks to fixed-width frames; a first snapshot attempt was discarded because `/workout/` correctly redirected to the active workout and the reported widths came from 404 pages.
- An empty Python heredoc opened a looping interactive prompt; it was stopped without effect.
- **Cleanup:** the demo account was reset to fresh data and kept; the temporary account, its login sessions, the harness's demo login sessions, harness and snapshot files, the temporary checkout, Chrome profiles, screenshots, logs, and scripts were removed; the dev server was stopped. The user's own account and data were untouched.

#### Manual Verification and a Change Requested After It

- **User's report:** "The final manual mobile layout and cross-account privacy checks passed. Both the other account's workout URL and direct video URL returned 404." Checks 1–6 of the checklist were not reported individually.
- **User's request:** "During manual verification, I identified one final improvement I want. My workout templates currently appear in alphabetical order: Legs, Pull, Push. I want to control their order. Add Move up and Move down options to the existing three-dot menu on workout templates. Requirements: Save the template order across page refreshes and login sessions. Keep ordering private to each user. Preserve existing templates and workout data. Set the demo templates to Push, Pull, Legs. Keep the interface simple and consistent with existing exercise reordering. Do not add drag-and-drop or new dependencies. Use a focused TDD cycle [...] Update the PRD, implementation plan, PROMPTS.md Session 16, and verification documentation [...] Stop when ready for my manual verification."
- **TDD (`training/tests/test_template_order.py`):** scaffolding (`WorkoutTemplate.position` and migration `0010`, a no-op `move_template()`, the `template-move` view and URL, Move up / Move down in the ⋯ menu); the test (creation order rather than A–Z, up/down swaps, ends and bad input ignored, GET 405, order kept after a fresh login, menu items, another user's template 404 with independent orders, new templates last); one mechanical fix before running (first checks moved into a sub-test); **RED** 6 sub-test failures on assertions (e.g. `Lists differ: ['Legs', 'Pull', 'Push'] != ['Push', 'Pull', 'Legs']`); **GREEN** order by `position`, new templates appended, swap-and-renumber in one transaction, a data migration numbering existing templates in their old A–Z order, demo templates Push, Pull, Legs.
- **Changed rule in an existing test:** the Phase 3 "cards sorted by name" test now expects the user's own order; the URL-walk test lists `template-move`.
- **Results (actual):** 144 tests OK; `check`, `makemigrations --check`, Ruff lint and format clean (63 files). The local database was backed up and migrated: every user's template order was the same before and after; workouts and sets unchanged; the existing demo account reordered to Push, Pull, Legs with the move service (its data not reset); the user's own template untouched. A 360 px screenshot showed the menu with Edit template, Move up, Move down, Delete template.
- **Docs:** PRD story 21 and Section 15 item 14, the plan (Phase 3 note and Phase 9), the README, and `docs/verification/phase-9.md`.
- **Cleanup:** snapshot files and the snapshot's own demo login session removed; older temporary files from earlier sessions removed from Claude's scratchpad (outside the repository). The pre-migration database backup is kept in the scratchpad until the user approves.

- **Final manual verification (user, December 4, 2026):** "I approve Phase 9. All eight final manual verification checks passed: Demo login and template display. Workout logging, previous performance, autosave, and PR badges. Video upload, playback, and retention after finishing. History search and exercise filtering. Completed workout editing and saving. Personal records. Cross-account workout and video privacy (both returned 404). Mobile layout at 360 px. All five additional template reordering checks also passed, including persistence after refreshing and logging out and back in." Physical phones, iPhone video, and MOV playback remain not verified (skipped at the user's direction).

#### Next Steps

- Phase 9 approved; marked complete in the plan; committed and pushed as `6a054f8` ("Add integration tests, demo data, README, and template ordering (phase 9)").
- **Fresh GitHub clone (actual):** cloned `6a054f8` into a new temporary folder and followed the README: `uv sync`, `migrate` (through `0010`), `seed_demo` (twice; the second left the account unchanged), `runserver`, demo login with Push, Pull, Legs; 144 tests OK, `check`, `makemigrations --check`, and Ruff clean. Recorded in `docs/verification/phase-9.md` (commit `ebab389`); the clone was deleted.
- `REFLECTION.md` is left for the user.

### Session 17: Final Submission Audit and Documentation Corrections

**Date:** December 4, 2026

**AI Tool:** Claude Code

#### Prompts Used

- Audit: "Perform a final read-only submission audit of StrengthTrack. Do not modify any files, add features, commit, or push anything. Verify the following: 1. All required project artifacts exist and are tracked by Git. 2. README.md identifies the location of every required artifact, including REFLECTION.md. 3. The example environment configuration requirement is satisfied. 4. PROMPTS.md documents all Claude Code sessions, significant agent redirections, and the major change made after manual verification. 5. All nine implementation phases are documented as complete and have corresponding Git commits. 6. REFLECTION.md contains all four completed reflection sections. 7. No real credentials, API keys, personal databases, or uploaded videos are tracked. 8. The working tree is clean and main matches origin/main. Report each item as PASS, FAIL, or NOT VERIFIED, with specific supporting evidence."
- Corrections: "I approve correcting the remaining submission issues identified in the final audit. 1. Update README.md to identify and link every required project artifact, including REFLECTION.md and CLAUDE.md. 2. Create a tracked .env.example file containing safe example values for DJANGO_SECRET_KEY, DJANGO_DEBUG, and DJANGO_ALLOWED_HOSTS. Ensure the README accurately explains how to use these configuration values. Do not introduce new dependencies or change application behavior. 3. Record the final submission audit and these documentation corrections in Session 17 of PROMPTS.md. 4. Do not modify REFLECTION.md or any application functionality. [...] 7. Repeat the eight-item final submission audit and report the results with supporting evidence."

#### Audit Results (read-only, before corrections)

- The repository does not contain the course's own submission checklist, so artifacts were checked against those named in `CLAUDE.md`, the PRD, the plan, and the audit items.
- **PASS:** 1 (artifacts tracked, apart from item 3), 4 (Sessions 1–16, redirections, and the template-order change after manual verification; the read-only audit itself was not logged because no files could be changed), 5 (all nine phases "Status: Complete" in the plan and verification records, with phase commits `81dc496` through `6a054f8`), 6 (the user's `REFLECTION.md`, commit `ced5fc9`, has four written sections), 7 (no tracked or historical databases, videos, `.env`, keys, logs, or personal email), 8 (clean tree; `HEAD` and `origin/main` both `ced5fc9`).
- **FAIL:** 2 (`README.md` did not mention `REFLECTION.md` or link `CLAUDE.md`); 3 (no `.env.example`, although `.gitignore` already allowed one with `!.env.example`).

#### Work Completed

- **`.env.example`** (new, tracked): `DJANGO_SECRET_KEY=replace-with-a-long-random-value`, `DJANGO_DEBUG=1`, `DJANGO_ALLOWED_HOSTS=localhost,127.0.0.1`, with comments. The values are placeholders or the app's own local defaults; no real secret.
- **README "Configuration":** states that nothing needs to be set for local use; that the app reads environment variables only and does not load `.env` itself (no loader was added, so no new dependency and no behavior change); how to copy `.env.example` to the Git-ignored `.env`, generate a key with Python's `secrets` module, and load `.env` into the current PowerShell window before `runserver`; that the variables last only for that window.
- **README "Project documents":** a table locating every artifact: `README.md`, `CLAUDE.md`, research, design decisions, prototype, PRD, plan, `PROMPTS.md`, verification records 1–9, `REFLECTION.md`, `.env.example`, and the test folders. `.env.example` added to the project structure.
- `REFLECTION.md` and application code were not modified.

#### Verification Results

- **Loading procedure (actual):** in a scratch folder, a copy of `.env.example` edited to `DJANGO_DEBUG=0` and an extra host was loaded with the README's PowerShell commands; Django then reported `DEBUG False`, `ALLOWED_HOSTS ['localhost', '127.0.0.1', '192.168.1.20']`, and the placeholder key (comment lines were skipped). The key-generation command printed a 67-character key. The scratch folder was deleted; no `.env` was created in the repository.
- **README links (actual):** all 21 relative links resolve to files or folders tracked by Git; the 3 external links are the uv and Git sites.

#### Next Steps

- Commit and push the documentation corrections, then repeat the eight-item audit.
