# Phase 8 Verification — Private Lift Videos

**Plan:** `docs/plans/strengthtrack-plan.md`, Phase 8 · **PRD stories:** 42–45; PRD §10 (video privacy)

## Environment

- Windows 11, Python 3.14.7, Django 6.1.4, uv, Ruff (dev dependency)
- Headless Google Chrome (installed version) for the htmx and playback checks and 360 px screenshots
- Automated checks run by Claude Code on December 4, 2026

## Automated Results (actual)

| Check | Command | Result |
|---|---|---|
| Test suite | `uv run python manage.py test` | **138 tests, OK** (123 from Phases 1–7, 15 new) |
| System check | `uv run python manage.py check` | No issues (0 silenced) |
| Migrations in sync | `uv run python manage.py makemigrations --check --dry-run` | No changes detected (Phase 8 adds `0009_session_set_video`) |
| Ruff lint | `uv run ruff check .` | All checks passed |
| Ruff format | `uv run ruff format --check .` | 57 files already formatted |

### TDD cycles

| Behavior | RED (before implementation) | GREEN |
|---|---|---|
| Uploads are validated on the server and stored privately (UUID names, any-case extension, size before reading, `ftyp` structure and brands, empty refused; refused uploads write nothing and keep the existing video) | `Regex didn't match: '^videos/[0-9a-f]{32}\.mp4$' not found in ''` (the stub stored nothing) | Passed; full suite 124 tests OK |
| Playback is private and supports byte ranges (200 streamed, 206 for single ranges, 416 for unsatisfiable, ignored malformed ranges; headers; 404 for other users, mismatched sessions, and media paths) | 12 sub-test failures: not streamed, `200 != 206` (×5), `200 != 416` (×3), not streamed (×3) | Passed; full suite 127 tests OK |
| Files are deleted only after a successful commit on every deletion path, and kept otherwise | 9 failures: files still present after remove, set removal, finish, discard, Save Changes, workout delete, account deletion; stale remove not refused; orphaned files | Passed; full suite 128 tests OK |

### Video rules (as implemented)

| Rule | Enforced by |
|---|---|
| One optional video per set | `SessionSet.video` (`FileField`, `upload_to="videos/"`) |
| `.mp4`/`.mov` (any case), not empty, ≤ 104,857,600 bytes (checked before reading), `ftyp` at offset 4 with a box size from 16 bytes to the file size and a supported video brand | `VideoForm.clean_video()`, `has_video_header()` (64-byte bounded read, position reset) |
| Stored as `videos/<uuid4 hex>.<ext>` in `private_media/` (git-ignored); no media route; `.url` never used | `attach_video()`; `config/urls.py` has no media route |
| Played only by the owner, through the set's own session; Range 206/416; `Cache-Control: private, no-store`; `nosniff`; type from the stored extension | `own_set()`, `stream_video()`, `FileRange` |
| Replace and remove only in an active workout; a completed workout's sheet plays, or attaches to a set without a video; its videos are removed in edit mode | `attach_video()`, `remove_video()` (422 with a message otherwise) |
| A stale replace or remove never overwrites or deletes a newer video | Conditional updates on the video the request saw (and on the workout still being active) |
| Old files are deleted only after commit, on every path (replace, remove, set removal, finish for unchecked sets, discard, Save Changes, workout delete, account deletion); a failed deletion is logged, not raised | `delete_video_file_on_commit()` (`on_commit`, `robust=True`), the `post_delete` signal in `training/signals.py` |
| A newly written file is deleted if the database update fails or the set changed | `attach_video()` |
| Cancel, unsaved actions, refused saves, and refused uploads keep existing videos | Nothing is written except by a valid Save Changes; refused uploads are rejected before any write |
| History cards show "· N video(s)" only when above zero | `history_sessions()` `video_count` annotation |
| A set with only a video needs confirmation to be removed; the finish dialog mentions videos | `has_recorded_work()`; `session.html` |

### Known limitations (documented, accepted by the user)

- **Header validation only.** The `ftyp` check confirms the file starts like an MP4/MOV video; it does not guarantee codec compatibility or a complete, playable file.
- **MOV playback depends on the browser.** iPhone Safari plays MP4 and MOV; other browsers may not play every MOV (for example HEVC). No conversion is done; the sheet says so.
- **Filesystem and database aren't one transaction.** Deletions wait for commit, so a row never points to a deleted file. The reverse can leave an unreferenced file in `private_media/`: a crash between writing a new file and committing its row, an outer transaction rolling back after the upload's own savepoint committed, or a file deletion that fails (logged). On Windows a file that is open, for example while it is being streamed, can't be deleted, so that deletion is logged and the file is left behind. Such files are never served (no row points to them). No cleanup job was added, by design.

## Other checks by Claude

- **Interaction harness** (headless Chrome, the real workout, completed-workout, and edit markup with vendored htmx 2.0.11, Bootstrap 5.3.9, the app stylesheet, and the app's `htmx-config`, against the dev server, as a temporary `harness@example.com` account). The video was a **real playable H.264 MP4** recorded in the browser with `MediaRecorder` (`video/mp4;codecs=avc1.42E01E`, `ftyp` brand `isom`, about 4 s, 185 KB). 28 of 28 checks passed:
  - **Active workout:** the set button said "Add video"; the sheet opened with the upload form; during a 30 MB upload the button was disabled and "Uploading…" showed, and a double submit sent one request (server log); afterwards the player showed and the set's button was filled.
  - **Typed values and autosave:** a reps value typed before the upload ("13", no change event yet) was still in the same input afterwards; firing its change then autosaved ("Saved").
  - **Playback and seeking:** the player loaded (duration 4.03 s), seeked to 2.00 s (206 responses), and played (2.60 s, not paused).
  - **Errors, replace, and remove:** a text file renamed `.mp4` was refused with "This video format is not supported…", and the existing video stayed. Replace showed the player again with no error. Remove asked "Delete this video?", then showed the upload form, and the button went back to outlined. Closing the sheet cleared it.
  - **Completed workout page:** attached a video to a set without one; replace and remove weren't offered, and the sheet pointed to Edit; playback and seeking as above.
  - **Edit mode:** "Remove video" appeared only for the set with a video. Marking it struck it through and showed Undo. + Add set kept the mark, a refused save (422) kept it, and Cancel asked first. The file was still served (206) before Save Changes; Save Changes went to the workout page, and the video then returned 404.
  - **Files on disk** after the run: exactly one, matching the only set that still referenced a video (replace, remove, and the edit-mode save had deleted the others).
  - **Finish** (service call on a new workout with a checked and an unchecked set, each with a video): the unchecked set's file was deleted and the checked set's kept.
- **360 px screenshots** (headless Chrome, page snapshots rendered for the same account): the workout page with a filled and outlined video button, the sheet with a video (player, MOV note, Replace, Remove), the sheet without a video, the completed workout page, its play-only sheet, edit mode with a staged "Remove video" and Undo, and History cards with "· 1 video". Every page was exactly 360 px wide (no horizontal scrolling).
- **Cleanup:** the temporary account was deleted with its 6 login sessions and its data. Deleting the account removed its four remaining video files after commit. One more file, left unreferenced by the Windows open-handle case above (my setup script), was deleted after checking that no set referenced it. `private_media/` (created by the run) was removed, as were the harness and snapshot files in `static/`, the Chrome profiles, screenshots, logs, and scripts. The dev server was stopped. No other user's data was touched.
- **Not verified:** MOV playback in any browser; any physical phone (iPhone or Android).

## Corrections

- **Double submit:** `hx-sync="this:drop"` was added to the upload form, alongside `hx-disabled-elt`, so a second submit while one is running is dropped. The first harness run checked the busy state too early on a small, fast upload; with a 30 MB file and polling, the busy state was confirmed.
- **Harness only (not app bugs):** the 422 swap needed the app's `htmx-config` on the harness page. A finish check first left a file because my script held it open (Windows); re-run cleanly, it was deleted. A relaunch reused a profile still in use and was re-run with a fresh one.
- **Messages:** the stale-change message became "This video was changed in the meantime. Please try again." (shared by upload and remove); removing a completed workout's video through the sheet endpoint gets "To remove this video, use Edit on the workout."
- **Phase 4 test:** the finish dialog test now expects "Unchecked sets (and any videos on them) will be discarded."
- **Normal test:** a count of " video" also matched the workout name "No videos"; it now counts the "· N video(s)" summary.

## Manual Browser Verification (user)

**Performed by the user, December 4, 2026.** The user reported: "All seven Phase 8 manual browser verification checks passed. I approve the completed phase." Phase 8 approved as complete.

The checklist given had eight items. The user reported seven passing checks and asked that privacy be distinguished as automated-only, so the two-account privacy item is recorded below as not manually verified. The remaining seven items are recorded as passed.

| Check | Result |
|---|---|
| 1. Attach a video in an active workout: "Uploading…", player shown, filled (not green) button, typed weight kept | Pass |
| 2. Play and seek; closing the sheet stops playback | Pass |
| 3. Text file renamed `.mp4` refused with the old video kept; replace with a real MP4 | Pass |
| 4. Remove a video with confirmation; removing a set that has a video asks first | Pass |
| 5. Finish: dialog mentions videos; unchecked set's video discarded; History card shows "· 1 video" | Pass |
| 6. Completed workout: play only (attach where no video); edit-mode "Remove video" with Undo, kept by + Add set, Cancel keeps the video, Save Changes removes it | Pass |
| 8. 360 px: workout page with the sheet open, completed page, edit mode; no horizontal scrolling | Pass |
| 7. Two-account privacy (another user's video URL → 404) | **Not manually verified.** Covered by automated tests: `test_video_playback.py` (Cycle 2: another user, mismatched session, logged out, no media routes) and `test_video_ui.py` (`test_video_endpoints_are_private_and_need_the_right_method`). |
| Server-side validation (extension, size limit, `ftyp` structure and brands, empty files) | **Automated only** beyond check 3: `test_video_upload.py` (Cycle 1). |
| File cleanup after commit on every deletion path, rollback and stale-change protection, failed-deletion logging | **Automated only** (`test_video_cleanup.py`, Cycle 3; `test_a_failed_file_delete_is_logged_not_raised`), plus the headless-harness disk checks above. The user observed the visible effects in checks 4–6. |
| MOV playback; physical iPhone or Android | **Not verified.** |

**Issues found:** none. No corrections were needed after manual verification. The known limitations above (header-only validation, browser-dependent MOV playback, Windows open-file deletion, and filesystem/database consistency) remain as documented.

**Status:** Phase 8 complete.
