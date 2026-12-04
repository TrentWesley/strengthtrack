# StrengthTrack

StrengthTrack is a private, mobile-first, dark-themed web app for logging strength training. You plan workouts as templates, log each set at the gym (weight, reps, and RPE) with last time's numbers beside every row, check off what you actually did, and review your history, personal records, and private lift videos.

It was built for CIDM 3312 as a local Django application. It runs on your own computer and can be opened from a phone on the same Wi-Fi network.

## Features

- **Accounts:** register and log in with an email address, stay logged in for 30 days, log out, change your password, and delete your account (password required, all data and videos removed).
- **Exercise library:** about 75 built-in exercises plus your own private custom exercises, with search, muscle-group and equipment filters, A–Z / Z–A sorting, and 25 per page. A custom exercise that has been used is archived instead of deleted, and can be restored.
- **Templates:** named workouts with ordered exercises (up/down buttons), a set count, a rep range, and an optional RPE target for each. Templates appear on the Workout tab in your own order (Move up / Move down in each card's ⋯ menu).
- **Workout logging:** start from a template or empty, one active workout at a time, autosave on every field, previous performance per set (`225 × 5 @8`), check and uncheck sets, add or remove sets and exercises, reorder exercises, rename, finish, or discard.
- **Personal records:** heaviest weight, best weight for each rep count (1RM–12RM), estimated one-rep max (Epley), and most reps, computed from finished workouts; provisional "New PR" badges while you train.
- **History:** completed workouts with name search, Newest/Oldest sort, an exercise filter, and 20 per page; a detail page; an edit mode with an explicit Save Changes / Cancel; and delete with confirmation.
- **Private videos:** one optional MP4 or MOV video (up to 100 MB) per set; upload, play with seeking, replace, and remove. Videos are stored outside every public folder and are only served to their owner.
- **Interface:** three bottom tabs (Workout, History, Exercises), bottom sheets, and htmx partial updates, designed for phones and usable at 360 px wide.

## Technology

- Python 3.14, Django 6.1, SQLite, managed with [uv](https://docs.astral.sh/uv/)
- Django templates with htmx 2.0.11 and Bootstrap 5.3.9, both vendored under `static/vendor/` (no CDN at runtime, no build step)
- Ruff for linting and formatting; Django's built-in test runner

There are no other dependencies.

## Setup (Windows PowerShell)

You need [Git](https://git-scm.com/) and [uv](https://docs.astral.sh/uv/getting-started/installation/). uv installs Python 3.14 itself if it isn't already on your computer.

```powershell
git clone https://github.com/TrentWesley/strengthtrack.git
cd strengthtrack
uv sync
uv run python manage.py migrate
uv run python manage.py seed_demo
uv run python manage.py runserver
```

Then open <http://127.0.0.1:8000/> and log in with the demo account that `seed_demo` printed:

- **Email:** `demo@strengthtrack.test`
- **Password:** `demo-lifts-2026`

To create your own account instead, use **Create an account** on the login page.

### Demo data

`uv run python manage.py seed_demo` creates the demo account with three templates (Push, Pull, Legs) and four weeks of finished workouts with gradually increasing weights, so previous performance, personal records, and history all have something to show. It has no videos and no active workout.

- Running it again leaves an existing demo account unchanged.
- `uv run python manage.py seed_demo --reset` replaces the demo account's templates, workouts, and custom exercises (and deletes any videos on them) with fresh demo data.
- The command never touches any other account. If an account with the demo email exists but no longer uses the demo password, it may be a real account, so the command refuses and changes nothing.

### Administrator account

```powershell
uv run python manage.py createsuperuser
```

Enter an email address and a password. The Django admin is at <http://127.0.0.1:8000/admin/>. There is no password recovery by email: an administrator resets a forgotten password there (Users → the user → the password section's reset link).

### Configuration

Settings come from environment variables with safe local defaults. **Nothing needs to be set for local use**; the setup above works without any of them.

| Variable | Default | Purpose |
|---|---|---|
| `DJANGO_SECRET_KEY` | A fixed local-development key | Set your own long random value for anything beyond local use |
| `DJANGO_DEBUG` | `1` (on) | Set to `0` to turn debug mode off |
| `DJANGO_ALLOWED_HOSTS` | `localhost,127.0.0.1` | Comma-separated host names or addresses the app answers to |

[`.env.example`](.env.example) lists these variables with safe example values. StrengthTrack reads environment variables only; it does **not** load a `.env` file by itself. To use the file:

1. Copy it to `.env` (Git ignores `.env`, so your values are never committed) and edit the values:

   ```powershell
   Copy-Item .env.example .env
   ```

   To generate your own secret key:

   ```powershell
   uv run python -c "import secrets; print(secrets.token_urlsafe(50))"
   ```

2. Load `.env` into the current PowerShell window, then start the server from that same window:

   ```powershell
   Get-Content .env | Where-Object { $_ -match '^\s*[A-Za-z_]+=' } | ForEach-Object {
       $name, $value = $_ -split '=', 2
       Set-Item -Path "Env:$($name.Trim())" -Value $value.Trim()
   }
   uv run python manage.py runserver
   ```

The variables last only for that window. A single variable can also be set directly, for example `$env:DJANGO_DEBUG = "0"`.

### Opening it on a phone (optional)

By default the app only answers on this computer. To open it from a phone on the **same trusted Wi-Fi network**:

1. Find this computer's IPv4 address with `ipconfig` (for example `192.168.1.20`).
2. Allow that address and listen on the network:

   ```powershell
   $env:DJANGO_ALLOWED_HOSTS = "localhost,127.0.0.1,192.168.1.20"
   uv run python manage.py runserver 0.0.0.0:8000
   ```

3. On the phone, open `http://192.168.1.20:8000/`. Windows may ask to allow Python through the firewall on private networks.

Debug mode is on by default, so only do this on a network you trust: with debug on, an error page shows technical details to whoever triggers it.

## Running the tests and checks

```powershell
uv run python manage.py test
uv run python manage.py check
uv run python manage.py makemigrations --check --dry-run
uv run ruff check .
uv run ruff format --check .
```

Tests use temporary folders for videos and never touch `db.sqlite3` or `private_media/`.

## Project structure

```
config/          Django project: settings, root URLs, WSGI/ASGI
accounts/        Custom User (email login), registration, password change, account deletion
training/        Exercises, templates, workouts, sets, records, history, videos
  services.py      Business rules (sessions, previous performance, records, badges, videos)
  forms.py         All input validation, including htmx endpoints and video uploads
  signals.py       Deletes a set's video file after the deletion is committed
  management/      The seed_demo command
  migrations/      Includes the built-in exercise data migration
  tests/           Tests by area, plus integration tests
templates/       Base layout, partials, and per-app pages
static/          Project CSS and vendored htmx and Bootstrap (with licenses)
private_media/   Uploaded videos (created on first upload; git-ignored; never served directly)
docs/            Research, prototypes, PRD, plan, and verification records
.env.example     Example configuration values (see Configuration)
```

## Project documents

| Artifact | Location |
|---|---|
| Project README (this file) | [`README.md`](README.md) |
| Engineering guidelines for Claude Code | [`CLAUDE.md`](CLAUDE.md) |
| Technical research | [`docs/research/strengthtrack-research.md`](docs/research/strengthtrack-research.md) |
| Design decisions | [`docs/plans/strengthtrack-design-decisions.md`](docs/plans/strengthtrack-design-decisions.md) |
| UI prototype (approved variant A; open in a browser) | [`docs/prototypes/index.html`](docs/prototypes/index.html) |
| Product requirements (PRD) | [`docs/plans/strengthtrack-prd.md`](docs/plans/strengthtrack-prd.md) |
| Implementation plan | [`docs/plans/strengthtrack-plan.md`](docs/plans/strengthtrack-plan.md) |
| AI engineering log | [`PROMPTS.md`](PROMPTS.md) |
| Verification records | [Phase 1](docs/verification/phase-1.md) · [Phase 2](docs/verification/phase-2.md) · [Phase 3](docs/verification/phase-3.md) · [Phase 4](docs/verification/phase-4.md) · [Phase 5](docs/verification/phase-5.md) · [Phase 6](docs/verification/phase-6.md) · [Phase 7](docs/verification/phase-7.md) · [Phase 8](docs/verification/phase-8.md) · [Phase 9](docs/verification/phase-9.md) |
| Final project reflection | [`REFLECTION.md`](REFLECTION.md) |
| Example environment configuration | [`.env.example`](.env.example) |
| Automated tests | [`accounts/tests/`](accounts/tests/) and [`training/tests/`](training/tests/) |

## Known limitations

- **Local only.** There is no deployment configuration; Django's deployment check warnings about HTTPS and secure cookies are expected.
- **No password recovery by email.** An administrator resets passwords in the Django admin.
- **Video playback depends on the browser and the video's codec.** Some MOV files (for example HEVC from an iPhone) may not play in some desktop browsers. No conversion is done.
- **Very old MOV files without an `ftyp` header are rejected.** The upload check reads the file's header only; it doesn't guarantee the video is complete or playable.
- **Files and the database aren't saved in one transaction.** A crash at the wrong moment, or a file that can't be deleted (on Windows, a file that is open, for example while it's playing), can leave an unused file in `private_media/`. Such files are never served.
- **Uploads over 100 MB are rejected after they arrive.** Django first receives the file into a temporary file, then the size check refuses it.
- **Not tested on a physical phone in the final verification.** Phone-sized layouts were checked in a desktop browser at 360, 390, and 430 px. iPhone video upload and MOV playback have not been verified.
