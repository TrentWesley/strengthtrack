# StrengthTrack Technical Research

> Researched December 3, 2026. Checked against Django 6.1 (installed 6.1.4, docs at docs.djangoproject.com/en/6.1/, source at the `stable/6.1.x` branch), htmx 2.0.11 (npm `latest`; htmx 4.0.x is on npm `next`), and Bootstrap 5.3.9.

This document supports the approved design in `docs/plans/strengthtrack-design-decisions.md` and does not change it. Section numbers such as "§9" refer to that file. Code blocks are **sketches for planning only**, not application code.

How this was checked: Django facts were checked against the 6.1 docs and against the Django 6.1.4 source installed in the project's `.venv` (`.venv/Lib/site-packages/django/`). The same files are linked below on GitHub (`stable/6.1.x`). "Secondary source" marks anything not taken from a primary source. "Unverified" marks anything I could not confirm.

---

## 1. Private Video Playback and Upload

### Research question

How should StrengthTrack accept MP4/MOV uploads of up to 100 MB, one per set, store them privately, and play them back only to their owner through a Django view? The playback has to work on iOS Safari, including seeking.

### Source links

- Django `FileResponse` docs: https://docs.djangoproject.com/en/6.1/ref/request-response/#fileresponse-objects
- Django 6.1 source, `FileResponse`: https://github.com/django/django/blob/stable/6.1.x/django/http/response.py
- Django ticket #22479, "Support byte range requests in django.views.static.serve": https://code.djangoproject.com/ticket/22479
- Django 6.1 release notes: https://docs.djangoproject.com/en/6.1/releases/6.1/
- Apple, Safari Web Content Guide, "Creating Video", section "Configuring Your Server" (archived, last updated 2016-12-12): https://developer.apple.com/library/archive/documentation/AppleApplications/Reference/SafariWebContent/CreatingVideoforSafarioniPhone/CreatingVideoforSafarioniPhone.html
- RFC 9110 (HTTP Semantics), §14.1.2 Byte Ranges, §14.2 Range, §14.4 Content-Range, §15.3.7 206, §15.5.17 416: https://www.rfc-editor.org/rfc/rfc9110.html#section-14
- Django file uploads: https://docs.djangoproject.com/en/6.1/topics/http/file-uploads/ and https://docs.djangoproject.com/en/6.1/ref/files/uploads/
- Django settings (`FILE_UPLOAD_MAX_MEMORY_SIZE`, `DATA_UPLOAD_MAX_MEMORY_SIZE`): https://docs.djangoproject.com/en/6.1/ref/settings/ and source https://github.com/django/django/blob/stable/6.1.x/django/conf/global_settings.py
- Django multipart parser source: https://github.com/django/django/blob/stable/6.1.x/django/http/multipartparser.py
- Django upload handler source (`StopUpload`): https://github.com/django/django/blob/stable/6.1.x/django/core/files/uploadhandler.py
- Django security guide, "User-uploaded content": https://docs.djangoproject.com/en/6.1/topics/security/#user-uploaded-content
- Apple QuickTime File Format, "File type compatibility atom ('ftyp')": https://developer.apple.com/documentation/quicktime-file-format/file_type_compatibility_atom
- WHATWG MIME Sniffing Standard, §6.2.1 "Signature for MP4": https://mimesniff.spec.whatwg.org/#signature-for-mp4
- Django `FieldFile.delete()` and `FileField`: https://docs.djangoproject.com/en/6.1/ref/models/fields/#django.db.models.fields.files.FieldFile.delete
- Django `QuerySet.delete()`: https://docs.djangoproject.com/en/6.1/ref/models/querysets/#delete
- Django `transaction.on_commit()`: https://docs.djangoproject.com/en/6.1/topics/db/transactions/#performing-actions-after-commit
- Django `static()` URL helper source: https://github.com/django/django/blob/stable/6.1.x/django/conf/urls/static.py
- Django `FileExtensionValidator`: https://docs.djangoproject.com/en/6.1/ref/validators/#fileextensionvalidator

### Key findings

**Range requests and 206 Partial Content**

- **Django 6.1 has no Range/206 support.** The 6.1 `FileResponse` docs describe only `as_attachment`, `filename`, and automatic `Content-Length`, `Content-Type`, and `Content-Disposition` headers. They say nothing about Range ([docs](https://docs.djangoproject.com/en/6.1/ref/request-response/#fileresponse-objects)).
  - The source agrees: `django/http/response.py` in 6.1.4 contains no occurrence of "range", and no Django module reads `HTTP_RANGE` or returns 206 (grep of the installed 6.1.4 package and of the `stable/6.1.x` [response.py](https://github.com/django/django/blob/stable/6.1.x/django/http/response.py)).
  - The 6.1 release notes do not mention Range ([release notes](https://docs.djangoproject.com/en/6.1/releases/6.1/)).
  - Ticket #22479, which asks for byte-range support in `django.views.static.serve`, is still open with "patch needs improvement" ([ticket](https://code.djangoproject.com/ticket/22479)).
- **iOS needs Range support.** Apple's "Configuring Your Server" section states: "HTTP servers hosting media files for iOS must support byte-range requests, which iOS uses to perform random access in media playback." It gives a test: `curl --range 0-99 <url> -o /dev/null` should download 100 bytes, not the whole file ([Apple](https://developer.apple.com/library/archive/documentation/AppleApplications/Reference/SafariWebContent/CreatingVideoforSafarioniPhone/CreatingVideoforSafarioniPhone.html)).
  - This page sits in Apple's Documentation Archive (last updated 2016). I found no newer Apple page that states the rule.
  - WebKit bug-tracker comments describe the same requirement: a 206 response with a valid `Content-Range`. These are secondary sources; see for example https://bugs.webkit.org/show_bug.cgi?id=156739.
- **The HTTP rules (RFC 9110):**
  - Byte ranges are inclusive, and offsets start at 0. Requests can be open-ended (`bytes=500-`) or suffix ranges (`bytes=-500` means the last 500 bytes) (§14.1.2).
  - A server MAY ignore Range and send a 200 response (§14.2).
  - A single-part 206 response MUST include `Content-Range: bytes first-last/complete-length` (§15.3.7.1).
  - A 416 response SHOULD include `Content-Range: bytes */complete-length` (§15.5.17).
  - `Accept-Ranges: bytes` tells clients that ranges are supported (§14.3).
  - Source: https://www.rfc-editor.org/rfc/rfc9110.html

**Upload limits**

- **Small files stay in memory, larger ones go to a temp file.** `FILE_UPLOAD_MAX_MEMORY_SIZE` defaults to 2,621,440 bytes (2.5 MB). Below that, an upload is kept in memory; above it, `TemporaryFileUploadHandler` streams it to a temp file. The default `FILE_UPLOAD_HANDLERS` is `[MemoryFileUploadHandler, TemporaryFileUploadHandler]` ([global_settings.py](https://github.com/django/django/blob/stable/6.1.x/django/conf/global_settings.py), [upload docs](https://docs.djangoproject.com/en/6.1/topics/http/file-uploads/)). A 100 MB video therefore goes to disk, not RAM, without any settings change.
- **`DATA_UPLOAD_MAX_MEMORY_SIZE` (default 2.5 MB) does not limit file parts.** In `multipartparser.py`, the byte counter that raises `RequestDataTooBig` only runs for `FIELD` items, not `FILE` items ([source](https://github.com/django/django/blob/stable/6.1.x/django/http/multipartparser.py)). It needs no change for video uploads.
- **Django has no setting for a maximum file size.**
  - The security guide recommends limiting upload size at the web server and says not to rely only on the two memory settings ([security](https://docs.djangoproject.com/en/6.1/topics/security/#user-uploaded-content)).
  - For a local-only app with no front web server, check the size in the form, using `UploadedFile.size` ([uploads ref](https://docs.djangoproject.com/en/6.1/ref/files/uploads/)).
  - A custom upload handler can raise `StopUpload(connection_reset=True)` to abort an upload in progress ([source](https://github.com/django/django/blob/stable/6.1.x/django/core/files/uploadhandler.py)). That adds complexity, and you don't need it here.

**Validating MP4/MOV files**

- **`content_type` comes from the client and can't be trusted.** The Django docs say: "you shouldn't trust that the uploaded file is actually this type" ([uploads ref](https://docs.djangoproject.com/en/6.1/ref/files/uploads/#django.core.files.uploadedfile.UploadedFile.content_type)).
- **The `ftyp` box gives a simple content check without new dependencies.**
  - The WHATWG MIME Sniffing Standard defines the browser's MP4 signature check ([§6.2.1](https://mimesniff.spec.whatwg.org/#signature-for-mp4)):
    1. The first 4 bytes give a big-endian box size.
    2. Bytes 4–7 must be `ftyp`.
    3. A brand starting with `mp4` must appear.
  - Apple's QuickTime spec says the `ftyp` atom is "functionally identical to the file type box defined in the ISO specifications for MPEG-4" ([Apple](https://developer.apple.com/documentation/quicktime-file-format/file_type_compatibility_atom)). It also says the atom is "optional, but strongly recommended. If present, it must be the first significant atom in the file", and that QuickTime files carry the brand `'qt  '`.
  - So checking for `ftyp` at byte offset 4 covers MP4 and modern MOV files. Very old MOV files without `ftyp` would be rejected.
  - Unverified: that every iPhone recording starts with `ftyp`. Test this with real phone videos during manual verification.
  - The ISO/IEC 14496-12 standard itself is paywalled and was not consulted.
- **Use `FileExtensionValidator` for the extension check.** Django includes it ([validators](https://docs.djangoproject.com/en/6.1/ref/validators/#fileextensionvalidator)).

**Deleting video files**

- **Django does not delete files when a model row is deleted.** The `FieldFile.delete()` docs say: "when a model is deleted, related files are not deleted. If you need to cleanup orphaned files, you'll need to handle it yourself" ([docs](https://docs.djangoproject.com/en/6.1/ref/models/fields/#django.db.models.fields.files.FieldFile.delete)). The 6.1 `files.py` source connects no delete signal.
- **A signal works better here than an overridden `Model.delete()`.**
  - `QuerySet.delete()` "does not call any `delete()` methods on your models", but it does "emit the `pre_delete` and `post_delete` signals for all deleted objects (including cascaded deletions)" ([querysets](https://docs.djangoproject.com/en/6.1/ref/models/querysets/#delete)).
  - Deleting a session or a user cascades to its sets without calling `Set.delete()`. An overridden `delete()` would therefore miss files, but a `post_delete` receiver catches them all.
  - Exception: Django 6.1 adds database-level `on_delete=DB_CASCADE`, which sends **no** signals ([6.1 release notes](https://docs.djangoproject.com/en/6.1/releases/6.1/)). Use the normal Python-level `models.CASCADE` on the chain from user to session to set.
- **Delete the file after the transaction commits.** If you delete it inside the transaction and the transaction rolls back, the file is gone but the row is not. Use `transaction.on_commit()` ([docs](https://docs.djangoproject.com/en/6.1/topics/db/transactions/#performing-actions-after-commit)).

**Keeping media private**

- **Django serves `MEDIA_ROOT` only if you add a route for it.** The `static()` helper serves it only when you add it to `urlpatterns`, and only when `DEBUG=True` ([source](https://github.com/django/django/blob/stable/6.1.x/django/conf/urls/static.py)).
- **Response headers.**
  - `SECURE_CONTENT_TYPE_NOSNIFF` defaults to `True`, so `SecurityMiddleware` sends `X-Content-Type-Options: nosniff` ([global_settings.py](https://github.com/django/django/blob/stable/6.1.x/django/conf/global_settings.py)).
  - Apple lists the MIME types as `.mov` = `video/quicktime` and `.mp4` = `video/mp4` ([Apple](https://developer.apple.com/library/archive/documentation/AppleApplications/Reference/SafariWebContent/CreatingVideoforSafarioniPhone/CreatingVideoforSafarioniPhone.html)).

### Recommended approach

1. **Storage:** keep the default `FileSystemStorage`.
   - Set `MEDIA_ROOT = BASE_DIR / "private_media"` and add `private_media/` to `.gitignore`.
   - **Never** add `static(settings.MEDIA_URL, ...)` to the URLconf. Never link to `FieldFile.url`; always link to the video view.
   - Use an `upload_to` callable that ignores the user's filename, for example `videos/<user_id>/<uuid4>.<ext>`.
   - This stays within "Django's standard file-storage system" (§12).
2. **Upload:** use a plain (non-htmx) `multipart/form-data` form on a small per-set video page.
   - Add `accept=".mp4,.mov,video/mp4,video/quicktime"` to the file input to help the phone's file picker. This is only a convenience; the server still validates.
   - Leave all upload settings at their defaults. Validate in the form's `clean_video()`:

   ```python
   # SKETCH
   MAX_VIDEO_BYTES = 100 * 1024 * 1024  # decided: 100 MiB (104,857,600 bytes)

   def clean_video(self):
       f = self.cleaned_data["video"]          # field also has FileExtensionValidator(["mp4", "mov"])
       if f.size > MAX_VIDEO_BYTES:
           raise ValidationError("Video must be 100 MB or smaller.")
       head = f.read(12)
       f.seek(0)
       if len(head) < 12 or head[4:8] != b"ftyp":
           raise ValidationError("This video format is not supported. Please upload an MP4 or MOV video recorded on a modern phone or camera.")
       return f
   ```

3. **Playback view:**
   - Look up the set filtered by owner, for example `get_object_or_404(SessionSet, pk=..., session_exercise__session__user=request.user)`. A non-owner then gets a 404 and learns nothing about whether the video exists.
   - Support single byte ranges, with a 200 `FileResponse` fallback. This is the smallest correct custom approach:

   ```python
   # SKETCH — single-range support per RFC 9110; multi-range requests fall back to 200
   RANGE_RE = re.compile(r"^bytes=(\d*)-(\d*)$")

   def stream_video(request, field_file, content_type):
       size = field_file.size
       f = field_file.open("rb")
       m = RANGE_RE.match(request.headers.get("Range", ""))
       if not m or (m[1] == "" and m[2] == ""):
           resp = FileResponse(f, content_type=content_type)        # 200, full file
       else:
           if m[1]:                                   # bytes=start- or bytes=start-end
               start = int(m[1])
               end = min(int(m[2]), size - 1) if m[2] else size - 1
           else:                                      # bytes=-N (suffix)
               start, end = max(size - int(m[2]), 0), size - 1
           if start >= size or start > end or (not m[1] and int(m[2]) == 0):
               f.close()
               resp = HttpResponse(status=416)
               resp["Content-Range"] = f"bytes */{size}"
               return resp
           f.seek(start)
           length = end - start + 1
           def chunks(remaining=length, block=64 * 1024):
               try:
                   while remaining > 0:
                       data = f.read(min(block, remaining))
                       if not data:
                           break
                       remaining -= len(data)
                       yield data
               finally:
                   f.close()
           resp = StreamingHttpResponse(chunks(), status=206, content_type=content_type)
           resp["Content-Length"] = str(length)
           resp["Content-Range"] = f"bytes {start}-{end}/{size}"
       resp["Accept-Ranges"] = "bytes"
       resp["Cache-Control"] = "private"
       return resp
   ```

   - Set `content_type` from the stored extension: `video/mp4` or `video/quicktime`.
   - `StreamingHttpResponse` registers the generator's `close()` as a resource closer. That runs the `finally` block and closes the file (6.1 [response.py](https://github.com/django/django/blob/stable/6.1.x/django/http/response.py), `_set_streaming_content`).
   - Test with Django's test client by sending `headers={"Range": "bytes=0-99"}`. Also run Apple's `curl --range 0-99` check during manual verification.
   - Use `<video controls playsinline preload="metadata" src="...">` (the browser's built-in player, §9).
4. **Deleting and replacing files:**
   - Add a `post_delete` receiver on the set model that calls `transaction.on_commit(lambda: storage.delete(name))`. This covers deleting a set, a session, a history edit, and a whole account.
   - When a video is replaced or removed, delete the old file explicitly in that view, after the save.
   - Keep `models.CASCADE`, not `DB_CASCADE`.

### Design decisions supported by the research

- **§9:** MP4/MOV only, 100 MB maximum, server-side type and size validation, play/replace/remove, owner-only access including direct URLs, files deleted with their set or session, the built-in player.
- **§10:** Account deletion removes videos. A cascade plus the `post_delete` receiver handles this.
- **§12:** Local private media directory, an authenticated view that checks ownership, standard file storage, and media excluded from Git.

---

## 2. Email-Based Accounts in Django 6.1

### Research question

How should StrengthTrack build email-only accounts: login by email with no username, case-insensitive unique email, 30-day sessions, password change, and account deletion with password confirmation? The answer should use only Django's built-in authentication.

### Source links

- Customizing authentication: https://docs.djangoproject.com/en/6.1/topics/auth/customizing/
- Using the auth system (views, `LoginView`, `LogoutView`, `PasswordChangeView`, `LoginRequiredMiddleware`): https://docs.djangoproject.com/en/6.1/topics/auth/default/
- Django 5.0 release notes (GET logout removed): https://docs.djangoproject.com/en/6.1/releases/5.0/
- Django 5.1 release notes (`LoginRequiredMiddleware`): https://docs.djangoproject.com/en/6.1/releases/5.1/
- Sessions: https://docs.djangoproject.com/en/6.1/topics/http/sessions/
- Settings (`SESSION_COOKIE_AGE`, `AUTH_PASSWORD_VALIDATORS`): https://docs.djangoproject.com/en/6.1/ref/settings/
- Password validation: https://docs.djangoproject.com/en/6.1/topics/auth/passwords/#password-validation
- Constraints: https://docs.djangoproject.com/en/6.1/ref/models/constraints/
- Field `db_collation`: https://docs.djangoproject.com/en/6.1/ref/models/fields/#django.db.models.CharField.db_collation
- Django SQLite notes: https://docs.djangoproject.com/en/6.1/ref/databases/#sqlite-notes
- SQLite collating sequences (NOCASE is ASCII-only): https://www.sqlite.org/datatype3.html#collating_sequences
- Source: `base_user.py`, `backends.py`, `forms.py`, `admin.py`, `views.py`, and the startproject settings template, all in https://github.com/django/django/tree/stable/6.1.x/django/contrib/auth and https://github.com/django/django/blob/stable/6.1.x/django/conf/project_template/project_name/settings.py-tpl

### Key findings

**Custom user model**

- **Set it up before the first migration.** The docs say to point `AUTH_USER_MODEL` at the custom model "before creating any migrations or running `manage.py migrate` for the first time." Changing it later "can't be done automatically and requires manually fixing your schema" ([customizing](https://docs.djangoproject.com/en/6.1/topics/auth/customizing/)).
- **`USERNAME_FIELD` rules.** The field "must be unique". `REQUIRED_FIELDS` "should *not* contain the `USERNAME_FIELD` or `password`" ([customizing](https://docs.djangoproject.com/en/6.1/topics/auth/customizing/)).
- **Two ways to build it.**
  - `AbstractUser` is the full default user as an abstract model. Inherited fields can be removed by setting them to `None`, for example `username = None` ([models topic, field name hiding](https://docs.djangoproject.com/en/6.1/topics/db/models/#field-name-hiding-is-not-permitted)).
  - `AbstractBaseUser` plus `PermissionsMixin` is the minimal alternative, but you have to declare `is_staff`, `is_active`, and `date_joined` yourself.
- **Built-in `normalize_email()` lowercases only the domain.** Source: `email_name + "@" + domain_part.lower()` ([base_user.py](https://github.com/django/django/blob/stable/6.1.x/django/contrib/auth/base_user.py)).
- **Login lookup is an exact match.** `ModelBackend.authenticate()` calls `get_by_natural_key(username)`, which by default is `self.get(**{USERNAME_FIELD: username})`, an exact match ([backends.py](https://github.com/django/django/blob/stable/6.1.x/django/contrib/auth/backends.py), [base_user.py](https://github.com/django/django/blob/stable/6.1.x/django/contrib/auth/base_user.py)). Overriding `get_by_natural_key` on the manager is the one hook needed for case-insensitive login.

**Making email case-insensitive: three options**

| Option | How | SQLite behavior | Verdict |
|---|---|---|---|
| A. Lowercase on input, plus `unique=True` | Store `email.strip().lower()` in the manager, forms, and `save()`. Lowercase the input in `get_by_natural_key`. | Plain B-tree unique index. Exact matches are fast and predictable. | **Simplest. Recommended.** |
| B. `UniqueConstraint(Lower("email"), name=...)` | Functional unique index ([constraints](https://docs.djangoproject.com/en/6.1/ref/models/constraints/#expressions)). | SQLite supports expression indexes (Django feature flag `supports_expression_indexes = True`). SQLite's `lower()` folds only ASCII. | Good extra guard, but redundant if A is applied everywhere. Login still needs a case-insensitive lookup. |
| C. `db_collation="NOCASE"` | Collation on the column ([docs](https://docs.djangoproject.com/en/6.1/ref/models/fields/#django.db.models.CharField.db_collation)) | NOCASE "only ASCII characters are case folded" ([SQLite](https://www.sqlite.org/datatype3.html#collating_sequences)). Django says collation names are not portable. | Not recommended. It ties the schema to SQLite. |

Django's SQLite notes also warn that for non-ASCII strings, `iexact` behaves like `exact` ([databases](https://docs.djangoproject.com/en/6.1/ref/databases/#substring-matching-and-case-sensitivity)). Lowercasing in Python (option A) avoids this problem.

**Forms and admin**

- **Which built-in forms need replacing.** `AuthenticationForm`, `SetPasswordForm`, `PasswordChangeForm`, and `AdminPasswordChangeForm` work with any `AbstractBaseUser`. `UserCreationForm` and `UserChangeForm` are "tied to `User`" and need subclassing ([customizing](https://docs.djangoproject.com/en/6.1/topics/auth/customizing/#custom-users-and-the-built-in-auth-forms)).
  - In 6.1, `BaseUserCreationForm` has `Meta.fields = ("username",)`. It runs password validators through `validate_password_for_user()` in `_post_clean()` ([forms.py](https://github.com/django/django/blob/stable/6.1.x/django/contrib/auth/forms.py)).
  - A subclass with `Meta.model = User`, `fields = ("email",)` and a `clean_email()` that lowercases is enough.
- **Admin.**
  - With an `AbstractUser` subclass you can reuse `django.contrib.auth.admin.UserAdmin` ([customizing](https://docs.djangoproject.com/en/6.1/topics/auth/customizing/#custom-users-and-django-contrib-admin)).
  - The 6.1 `UserAdmin` refers to `username` in `fieldsets`, `add_fieldsets` (`("username", "usable_password", "password1", "password2")`), `list_display`, `search_fields`, and `ordering`, and its `add_form` is `AdminUserCreationForm` ([admin.py](https://github.com/django/django/blob/stable/6.1.x/django/contrib/auth/admin.py)). Override all of these with `email`.
  - The admin "change password" page provides the administrator reset that the Known Limitations section relies on.

**Login, logout, and password change**

- **Logout must be a POST.** `LogoutView` logs out "on `POST` requests". The 5.0 release notes say "Support for logging out via `GET` requests ... is removed". The 6.1 source has `http_method_names = ["post", "options"]` ([auth default](https://docs.djangoproject.com/en/6.1/topics/auth/default/#django.contrib.auth.views.LogoutView), [5.0 notes](https://docs.djangoproject.com/en/6.1/releases/5.0/), [views.py](https://github.com/django/django/blob/stable/6.1.x/django/contrib/auth/views.py)).
- **`LoginView`.** The default template is `registration/login.html`, and `redirect_authenticated_user` defaults to `False`.
- **Redirect settings.** In 6.1 `global_settings`, `LOGIN_URL = "/accounts/login/"` and `LOGOUT_REDIRECT_URL = None`. Set `LOGIN_REDIRECT_URL` and `LOGOUT_REDIRECT_URL` explicitly.
- **`PasswordChangeView` keeps the user logged in.** It calls `update_session_auth_hash()`, so the current session stays valid. Other sessions are invalidated because the session hash is derived from the password ([auth default](https://docs.djangoproject.com/en/6.1/topics/auth/default/#session-invalidation-on-password-change)).
- **`LoginRequiredMiddleware` (added in 5.1)** makes every view require login by default. Built-in views such as `LoginView` are already decorated with `login_not_required` ([5.1 notes](https://docs.djangoproject.com/en/6.1/releases/5.1/), [views.py](https://github.com/django/django/blob/stable/6.1.x/django/contrib/auth/views.py)).

**Sessions**

- **Defaults.** `SESSION_COOKIE_AGE` defaults to 1,209,600 seconds (2 weeks), and `SESSION_EXPIRE_AT_BROWSER_CLOSE` defaults to `False` ([global_settings.py](https://github.com/django/django/blob/stable/6.1.x/django/conf/global_settings.py)).
- **Expiry counts from the last modification, not the last visit.** Reading a session "is not considered activity". The cookie's expiry is refreshed only when the session is modified, unless `SESSION_SAVE_EVERY_REQUEST = True` ([sessions](https://docs.djangoproject.com/en/6.1/topics/http/sessions/)).
- **Expired sessions need cleanup.** The database backend needs `manage.py clearsessions` to purge expired rows ([sessions](https://docs.djangoproject.com/en/6.1/topics/http/sessions/#clearing-the-session-store)).

**Password validators**

- `global_settings.AUTH_PASSWORD_VALIDATORS = []`, but the `startproject` template enables four validators: `UserAttributeSimilarityValidator`, `MinimumLengthValidator` (default `min_length=8`), `CommonPasswordValidator`, and `NumericPasswordValidator` ([settings template](https://github.com/django/django/blob/stable/6.1.x/django/conf/project_template/project_name/settings.py-tpl), [password_validation.py](https://github.com/django/django/blob/stable/6.1.x/django/contrib/auth/password_validation.py)).

### Recommended approach

- **User model.** Create a `users` (or `accounts`) app at project start with `class User(AbstractUser)`.
  - Set `username = None`, `email = models.EmailField("email address", unique=True)`, `USERNAME_FIELD = "email"`, `REQUIRED_FIELDS = []`, and `objects = UserManager()`.
  - Optionally also set `first_name = None` and `last_name = None` (§10 excludes profile fields).
  - Set `AUTH_USER_MODEL` **before the first `migrate`**.
- **Manager.** Write a `UserManager(BaseUserManager)` with:
  - `_normalize(email)`, which returns `email.strip().lower()`
  - `create_user(email, password=None, **extra)`
  - `create_superuser(...)`, which sets `is_staff` and `is_superuser`
  - `get_by_natural_key(email)`, which returns `self.get(email=self._normalize(email))`
  - The model's `save()` (or `clean()`) also lowercases the email.
- **Optional guard.** Add `UniqueConstraint(Lower("email"), name="user_email_ci_unique")` if you want a database-level guard. It is cheap, but option A already covers the requirement.
- **Forms.**
  - Signup: subclass `BaseUserCreationForm` (Meta: `model = User`, `fields = ("email",)`) with a `clean_email()` that lowercases.
  - Login: the built-in `LoginView` and `AuthenticationForm`.
  - Password change: the built-in `PasswordChangeView`.
  - Logout: a small `<form method="post">` with `{% csrf_token %}` that posts to `LogoutView`.
- **Admin.** Subclass `UserAdmin` and replace `username` with `email` in `fieldsets`, `add_fieldsets`, `list_display`, `search_fields`, and `ordering`. Set `add_form` to a subclass of `AdminUserCreationForm` with `Meta.model = User` and `fields = ("email",)`.
- **Settings.**
  - `SESSION_COOKIE_AGE = 60 * 60 * 24 * 30` and keep `SESSION_EXPIRE_AT_BROWSER_CLOSE = False`.
  - Keep the four startproject validators.
  - Add `LoginRequiredMiddleware` as a safety net. Ownership checks in every query are still required (§10).
- **Account deletion.**
  - Use a custom view with a form containing one password field. Validate it with `request.user.check_password(password)`.
  - On success: `user = request.user`, then `logout(request)`, then `user.delete()`.
  - Python-level `CASCADE` removes the user's sessions, templates, and custom exercises, and the `post_delete` receiver from topic 1 removes the video files.

### Design decisions supported by the research

- **§10:** Email login with no username, case-insensitive unique email, Django password hashing and validators, 30-day login, password change, account deletion with password confirmation that removes all data and videos, and per-user access.
- **Known Limitations:** The admin user change page includes the built-in password-reset form, so an administrator can reset a forgotten password.

---

## 3. htmx with Django

### Research question

Which htmx version should StrengthTrack use, and how should it be included without a build step? It also covers how to handle CSRF, whether django-htmx is worth adding, and patterns for autosave, set checking, validation errors, a "saved" indicator, and a history panel.

### Source links

- htmx home (current version, htmx 4 banner): https://htmx.org/
- htmx 2 docs: https://htmx.org/docs/ (installation, CSRF, response handling, indicators, config)
- htmx 4.0.0 release announcement (Aug 28, 2026): https://four.htmx.org/announcements/2026-08-28-htmx-4.0.0-is-released/
- htmx 4 "What's New": https://four.htmx.org/docs/whats-new-in-htmx-4/
- npm dist-tags for `htmx.org` (`latest: 2.0.11`, `next: 4.0.2`, checked via https://registry.npmjs.org/htmx.org)
- htmx reference (request/response headers, attributes): https://htmx.org/reference/
- `hx-swap`: https://htmx.org/attributes/hx-swap/ · `hx-swap-oob`: https://htmx.org/attributes/hx-swap-oob/ · `hx-trigger`: https://htmx.org/attributes/hx-trigger/ · `hx-target`: https://htmx.org/attributes/hx-target/
- htmx license (Zero-Clause BSD): https://github.com/bigskysoftware/htmx/blob/master/LICENSE
- Django CSRF with AJAX: https://docs.djangoproject.com/en/6.1/howto/csrf/#using-csrf-protection-with-ajax
- Django 6.0 release notes (template partials): https://docs.djangoproject.com/en/6.1/releases/6.0/
- Django template partials: https://docs.djangoproject.com/en/6.1/ref/templates/language/#template-partials
- django-htmx docs (version 1.29.0): https://django-htmx.readthedocs.io/en/latest/ , installation: https://django-htmx.readthedocs.io/en/latest/installation.html , HTTP tools: https://django-htmx.readthedocs.io/en/latest/http.html , tips: https://django-htmx.readthedocs.io/en/latest/tips.html

### Key findings

**Which htmx version**

- **htmx 2.0.11 is the documented current line.** The htmx.org homepage install snippet pins `htmx.org@2.0.11`, and the docs say "the latest version of htmx is 2.x" ([htmx.org](https://htmx.org/), [docs](https://htmx.org/docs/)).
- **htmx 4.0 is released but not the default.** It came out on Aug 28, 2026. Per the announcement, "2.x will remain `latest` and the 4.0 line will remain `next` until some point in early 2027", and "htmx 2 will continue to be supported indefinitely" ([announcement](https://four.htmx.org/announcements/2026-08-28-htmx-4.0.0-is-released/)). npm currently shows `latest: 2.0.11`, `next: 4.0.2`.
- **htmx 4 changes defaults that affect this project** ([announcement](https://four.htmx.org/announcements/2026-08-28-htmx-4.0.0-is-released/), [what's new](https://four.htmx.org/docs/whats-new-in-htmx-4/)):
  - Attribute inheritance becomes opt-in, so you write `hx-headers:inherited`.
  - 4xx/5xx responses **are** swapped by default.
  - Requests use `fetch()` instead of XHR, and event names are renamed.
- **No build step is needed.** "using it is as simple as adding a `<script>` tag". The docs also suggest you "consider not using CDNs in production", and the next easiest option is to "copy it into your project" ([docs](https://htmx.org/docs/#installing)). The license is Zero-Clause BSD, so committing the file to a public repo is fine ([LICENSE](https://github.com/bigskysoftware/htmx/blob/master/LICENSE)).

**CSRF**

- Django expects an `X-CSRFToken` header (setting `CSRF_HEADER_NAME`, default `HTTP_X_CSRFTOKEN`) on AJAX requests ([Django CSRF](https://docs.djangoproject.com/en/6.1/howto/csrf/#using-csrf-protection-with-ajax), [global_settings.py](https://github.com/django/django/blob/stable/6.1.x/django/conf/global_settings.py)).
- The htmx docs say the `html` and `body` elements are "effective global vehicles for adding the CSRF token" through `hx-headers` ([docs](https://htmx.org/docs/#csrf-prevention)).
- django-htmx's tip uses `<body hx-headers='{"x-csrftoken": "{{ csrf_token }}"}'>`: the `{{ csrf_token }}` variable, not the `{% csrf_token %}` tag ([tips](https://django-htmx.readthedocs.io/en/latest/tips.html)).

**django-htmx**

- **What it provides.** Version 1.29.0 supports Django 5.2–6.1 and Python 3.11–3.15 ([installation](https://django-htmx.readthedocs.io/en/latest/installation.html)). It provides:
  - `HtmxMiddleware`, which adds `request.htmx`
  - `HttpResponseClientRedirect` (`HX-Redirect`), `HttpResponseClientRefresh` (`HX-Refresh`), `HttpResponseLocation` (`HX-Location`), and `HttpResponseStopPolling` (status 286)
  - the helpers `retarget`, `reswap`, `reselect`, `push_url`, `replace_url`, and `trigger_client_event`
  - an `{% htmx_script %}` tag

  Source: [HTTP tools](https://django-htmx.readthedocs.io/en/latest/http.html).
- **Each of these only reads or sets a header.** htmx sends `HX-Request: true` on every request, and the response headers above are plain headers ([reference](https://htmx.org/reference/)). In plain Django you would write `request.headers.get("HX-Request") == "true"` and `response["HX-Redirect"] = url`.

**Partial templates**

- **Django 6.0 has built-in template partials.** `{% partialdef name %}`/`{% partial name %}`, the `inline` argument, and `render(request, "page.html#name", ...)` ([6.0 notes](https://docs.djangoproject.com/en/6.1/releases/6.0/), [templates](https://docs.djangoproject.com/en/6.1/ref/templates/language/#template-partials)). The third-party django-template-partials package mentioned in django-htmx's tips is no longer needed.

**Response handling**

- **htmx 2 does not swap 4xx/5xx responses by default.** The default `responseHandling` is `[{code:"204", swap:false}, {code:"[23]..", swap:true}, {code:"[45]..", swap:false, error:true}, {code:"...", swap:false}]`.
- **422 can be made to swap with no JavaScript.** The docs show an `htmx-config` `<meta>` tag with a `{"code":"422","swap":true}` entry ([docs](https://htmx.org/docs/#response-handling)).
- **`hx-swap="none"` still processes out-of-band elements.** The docs say it "Does not append content from response (out of band items will still be processed)" ([hx-swap](https://htmx.org/attributes/hx-swap/)).
  - Unverified: whether out-of-band elements are processed for error responses that are not swapped. The `hx-swap-oob` page does not say ([hx-swap-oob](https://htmx.org/attributes/hx-swap-oob/)).
- **Focus is preserved only for inputs with an `id`.** "htmx preserves focus between requests for inputs that have a defined id attribute" ([hx-swap](https://htmx.org/attributes/hx-swap/)). Replacing a whole set row while the user is moving from the weight field to the reps field risks losing focus or a half-typed value. Autosave should therefore not replace the row.
- **Request indicators.** htmx adds the `htmx-request` class during a request, and `.htmx-indicator` elements become visible while it is present ([docs](https://htmx.org/docs/#indicators)).

### Recommended approach

- **Use htmx 2.0.11 and vendor it.**
  - Download `https://cdn.jsdelivr.net/npm/htmx.org@2.0.11/dist/htmx.min.js` to `static/vendor/htmx/htmx-2.0.11.min.js`, add its `LICENSE`, and load it with `{% static %}`.
  - Reason: most current docs, tutorials, and Django examples target 2.x, it is the npm `latest`, and it is supported indefinitely.
  - Moving to 4.x later is a separate, contained task (mainly inheritance and error-swap defaults).
- **CSRF:** `<body hx-headers='{"X-CSRFToken": "{{ csrf_token }}"}'>`.
- **Do not add django-htmx.**
  - It saves only a few lines of header handling, and the simplicity principle favors fewer dependencies.
  - Use `request.headers.get("HX-Request") == "true"` where needed, and set `HX-Redirect` directly (for example, after Finish or Discard).
- **Allow 422 to swap.** Add this to the base template `<head>` so 422 validation responses swap without JavaScript:

  ```html
  <meta name="htmx-config" content='{"responseHandling":[{"code":"204","swap":false},{"code":"[23]..","swap":true},{"code":"422","swap":true},{"code":"[45]..","swap":false,"error":true},{"code":"...","swap":false}]}'>
  ```

  Render rows with partials (`render(request, "workouts/session.html#set-row", ctx)`). The full page and the htmx responses then share one template.
- **Patterns** (sketches):
  - **Autosave a field.** Put the inputs inside the set row with `hx-post="{% url 'set-save' s.pk %}" hx-trigger="change" hx-include="closest .set-row" hx-swap="none"`.
    - The server validates and saves the fields.
    - On success it returns 200 with an out-of-band status element, for example `<span id="set-{{ s.pk }}-status" hx-swap-oob="true">Saved</span>`.
    - On invalid input it returns 422 with an out-of-band error element. The 422 meta config makes sure it is processed.
    - Give every input a stable `id` so htmx can preserve focus.
  - **Check a set.** The checkmark uses `hx-post="{% url 'set-toggle' s.pk %}" hx-include="closest .set-row" hx-target="closest .set-row" hx-swap="outerHTML"`.
    - Sending the current field values with the check avoids a race with a pending autosave.
    - The server validates per §4, saves, and returns the whole row with its completed styling and any PR badge.
    - On invalid input it returns 422 with the row showing Bootstrap `.is-invalid` and `.invalid-feedback`.
  - **"Saved" indicator.** Use the out-of-band status span above. Optionally add an `.htmx-indicator` "Saving…" span, shown automatically during the request.
  - **Exercise history panel.** A History button with `hx-get="{% url 'exercise-history' ex.pk %}" hx-target="#history-panel-body"` that fills a Bootstrap offcanvas or modal.
    - The page is not navigated away, so no input state is lost.
    - Because autosave already persisted the fields on `change` (which fires when the field loses focus), nothing is lost even if the user then leaves the page.
  - **Add or remove set, add exercise, search.** Same approach: `hx-post` or `hx-get` returning a partial, with `hx-target` set to the card or list.

### Design decisions supported by the research

- **§11:** htmx for autosave, completing sets, adding and removing sets, search, and the history view; clear saved and error feedback; minimal custom JavaScript (none needed for these patterns).
- **§5:** Automatic saving lets the user resume.
- **§3:** The history panel never loses progress.
- **§4:** Server-side validation when a set is checked.
- **Guiding Principle:** No extra Python dependency for htmx.

---

## 4. Bootstrap 5

### Research question

Which Bootstrap version should StrengthTrack use, and should it come from a CDN or be vendored? It also covers what the JS bundle needs, how to lay out a compact set row on a ~360px screen with no horizontal scrolling, and the mobile keyboard and viewport details.

### Source links

- Bootstrap 5.3 introduction (version, CDN with SRI, bundle includes Popper, viewport meta): https://getbootstrap.com/docs/5.3/getting-started/introduction/
- Bootstrap download: https://getbootstrap.com/docs/5.3/getting-started/download/
- Bootstrap blog (5.3.9 release; 6.0 alphas): https://blog.getbootstrap.com/
- npm dist-tags for `bootstrap` (`latest: 5.3.9`, `next: 6.0.0-alpha.2`, checked via https://registry.npmjs.org/bootstrap)
- Bootstrap license (MIT): https://github.com/twbs/bootstrap/blob/main/LICENSE
- Grid: https://getbootstrap.com/docs/5.3/layout/grid/ · Gutters: https://getbootstrap.com/docs/5.3/layout/gutters/
- Form controls: https://getbootstrap.com/docs/5.3/forms/form-control/ · Validation: https://getbootstrap.com/docs/5.3/forms/validation/
- Navbar placement (fixed-bottom): https://getbootstrap.com/docs/5.3/components/navbar/#placement
- MDN `inputmode`: https://developer.mozilla.org/en-US/docs/Web/HTML/Reference/Global_attributes/inputmode
- MDN `<input type="number">`: https://developer.mozilla.org/en-US/docs/Web/HTML/Reference/Elements/input/number

### Key findings

**Version and files**

- **Bootstrap 5.3.9 is the current stable version.** The docs footer says "Currently v5.3.9" ([intro](https://getbootstrap.com/docs/5.3/getting-started/introduction/)). Bootstrap 6 is in alpha (Alpha 2 posted Nov 23, 2026), and npm `next` is `6.0.0-alpha.2` ([blog](https://blog.getbootstrap.com/)). Do not use the alpha.
- **CDN tags (from the official docs):**

  ```html
  <link href="https://cdn.jsdelivr.net/npm/bootstrap@5.3.9/dist/css/bootstrap.min.css" rel="stylesheet" integrity="sha384-yEPZ7jP9S0QKiUQ0m3jjsO4ProIW7wvR9gXkI7JOGa2XVsw53Yke2bsdkBbjmmiX" crossorigin="anonymous">
  <script src="https://cdn.jsdelivr.net/npm/bootstrap@5.3.9/dist/js/bootstrap.bundle.min.js" integrity="sha384-WyOxWvTyr1QaMPfiPJSv76iReVthorl5uWlFtZPyK0IEB0hGzo9y5Bp9mYanr8Bu" crossorigin="anonymous"></script>
  ```

- **The bundle includes Popper.** `bootstrap.bundle.min.js` includes Popper, which dropdowns, popovers, and tooltips need. Nothing else is required ([intro](https://getbootstrap.com/docs/5.3/getting-started/introduction/)). The "small menu for Edit and Delete" (§13) is a dropdown, so use the bundle.
- **Viewport meta tag is required.** Bootstrap requires `<meta name="viewport" content="width=device-width, initial-scale=1">` "for proper responsive behavior in mobile devices" ([intro](https://getbootstrap.com/docs/5.3/getting-started/introduction/)).
- **License:** MIT ([LICENSE](https://github.com/twbs/bootstrap/blob/main/LICENSE)). Vendoring the compiled files in a public repo is allowed if the license is kept.

**Layout and forms**

- **Grid basics.**
  - Below 576px is the `xs` tier, with no container max-width.
  - `.col` columns share the space equally, `.col-auto` sizes to content, and `.col-{n}` spans n of 12 columns.
  - Gutters use `g-0`…`g-5`, where `g-1` = `$spacer * .25` (0.25rem by default) and `g-0` removes them.
  - Larger gutters can overflow a container unless you add matching padding or `.overflow-hidden`.
  - Sources: [grid](https://getbootstrap.com/docs/5.3/layout/grid/), [gutters](https://getbootstrap.com/docs/5.3/layout/gutters/).
- **Input sizing and validation styles.** `.form-control-sm` makes inputs smaller ([form-control](https://getbootstrap.com/docs/5.3/forms/form-control/)). `.is-invalid` with `.invalid-feedback` styles server-side errors ([validation](https://getbootstrap.com/docs/5.3/forms/validation/)).
- **iOS zoom on small inputs (secondary/unverified).** iOS Safari is widely reported to zoom the page when an input with a font size under 16px gets focus. `.form-control-sm` uses a smaller font. I did not find an Apple primary source for this, so treat it as **Unverified** and check it on a real iPhone.
- **Fixed bottom navigation.** `.fixed-bottom` navbars use `position: fixed` and "may require custom CSS" padding so they don't cover content ([navbar](https://getbootstrap.com/docs/5.3/components/navbar/#placement)). For a bottom navbar that means `padding-bottom` on `<body>`. Bootstrap documents only the top case, so that detail is inferred.
- **Phone keyboards.**
  - `inputmode="decimal"` brings up a keyboard with "digits and decimal separator", and `inputmode="numeric"` one with "digits 0–9".
  - `inputmode` "doesn't cause any validity requirements".
  - MDN suggests not using `type="number"` unless spin buttons help, because of accidental increments ([inputmode](https://developer.mozilla.org/en-US/docs/Web/HTML/Reference/Global_attributes/inputmode), [number](https://developer.mozilla.org/en-US/docs/Web/HTML/Reference/Elements/input/number)).
  - Django's `DecimalField` form field renders `type="number"` by default, so override the widget.

### Recommended approach

- **Vendor Bootstrap 5.3.9** (compiled CSS plus `bootstrap.bundle.min.js` plus `LICENSE`) under `static/vendor/bootstrap-5.3.9/`.
  - Why vendor rather than use the CDN: the app is local-only and phones reach it over the LAN. Vendoring removes any need for internet access at the gym, keeps the version pinned in Git for graders, and matches how htmx is handled.
  - To confirm the downloaded files are the official ones, compute their sha384 and compare with the SRI hashes above, for example `openssl dgst -sha384 -binary file | openssl base64 -A`.
  - Use no Bootstrap Icons package. Use short text labels or a tiny inline SVG for the video and check buttons, to avoid a second dependency.
- **Set row sketch** for a ~360px viewport (about 336px of content after the container's padding):

  ```html
  <!-- SKETCH -->
  <div class="row g-1 align-items-center set-row" id="set-{{ s.pk }}">
    <div class="col-auto small fw-semibold" style="width:1.5rem">{{ s.position }}</div>
    <div class="col small text-body-secondary text-truncate">{{ prev|default:"—" }}</div>
    <div class="col-3"><input id="w-{{ s.pk }}" name="weight" class="form-control px-1 text-center" inputmode="decimal" autocomplete="off"></div>
    <div class="col-2"><input id="r-{{ s.pk }}" name="reps" class="form-control px-1 text-center" inputmode="numeric" pattern="[0-9]*" autocomplete="off"></div>
    <div class="col-2"><input id="e-{{ s.pk }}" name="rpe" class="form-control px-1 text-center" inputmode="decimal" autocomplete="off"></div>
    <div class="col-auto"><a class="btn btn-sm btn-outline-secondary px-1" href="...">Vid</a></div>
    <div class="col-auto"><button class="btn btn-sm btn-outline-success px-2" ...>✓</button></div>
  </div>
  ```

  - Use the default `.form-control` size (16px text) with the `px-1` padding utility, rather than `.form-control-sm`, to avoid the reported iOS zoom.
  - The "previous" column is the squeezed one at 360px. Decided after review: a compact format such as `225 × 5 @8`, omitting the RPE part when RPE was not recorded.
  - Check the layout in browser device mode at 360px and on a real phone (§14).
- **Bottom navigation:** `<nav class="navbar fixed-bottom bg-body-tertiary border-top">` with three equal `.col` links (Workout, History, Exercises), plus `body { padding-bottom: <nav height>; }` in a small project CSS file.

### Design decisions supported by the research

- **§11:** Bootstrap, mobile-first, clean and minimal styling.
- **§13:** Three bottom tabs, the header menu (dropdown needs the bundle with Popper), the set-row contents, and readability on small phones without horizontal scrolling.
- **§8:** Decimal weight entry, using `inputmode="decimal"`.
- **§12:** README setup works offline once the repo is cloned.

---

## 5. Model Relationships: Templates, Sessions, Exercises, Sets

### Research question

What is the simplest correct schema for the approved design that demonstrates both one-to-many and many-to-many relationships? It covers how to model templates↔exercises and sessions↔exercises as many-to-many relationships with intermediary models, how to order exercise lists, which `on_delete` behavior supports archiving, how to share built-in exercises while keeping per-user names unique without regard to case, how to store ranges, how to copy a template when a session starts, and how to enforce one active session per user.

### Source links

- Model field reference (`on_delete`, `DecimalField`, `FileField`): https://docs.djangoproject.com/en/6.1/ref/models/fields/
- `on_delete` source (6.1, incl. `DB_CASCADE`): https://github.com/django/django/blob/stable/6.1.x/django/db/models/deletion.py
- Models topic, "Extra fields on many-to-many relationships": https://docs.djangoproject.com/en/6.1/topics/db/models/#extra-fields-on-many-to-many-relationships
- Model Meta options (`ordering`, `order_with_respect_to`, `indexes`, `constraints`): https://docs.djangoproject.com/en/6.1/ref/models/options/
- Constraints (`CheckConstraint`, `UniqueConstraint`): https://docs.djangoproject.com/en/6.1/ref/models/constraints/
- `CheckConstraint` source (6.1): https://github.com/django/django/blob/stable/6.1.x/django/db/models/constraints.py
- Django 5.1 notes (`check` deprecated) and 6.0 notes (`check` removed): https://docs.djangoproject.com/en/6.1/releases/5.1/ , https://docs.djangoproject.com/en/6.1/releases/6.0/
- Validating objects / ModelForm validation: https://docs.djangoproject.com/en/6.1/ref/models/instances/#validating-objects
- Validators (`MinValueValidator`): https://docs.djangoproject.com/en/6.1/ref/validators/
- `bulk_create` caveats: https://docs.djangoproject.com/en/6.1/ref/models/querysets/#bulk-create
- Transactions (`atomic`): https://docs.djangoproject.com/en/6.1/topics/db/transactions/

### Key findings

**Ordered lists of exercises**

- **A through model is a model with two foreign keys plus extra fields.** Django's `ManyToManyField(through=...)` example uses an intermediate model holding both foreign keys and the extra fields. The docs add: "You may prefer to create instances of the intermediate model directly" ([models topic](https://docs.djangoproject.com/en/6.1/topics/db/models/#extra-fields-on-many-to-many-relationships)).
- **Decision (after review): use `ManyToManyField(through=...)`.** The project must demonstrate both one-to-many and many-to-many relationships. `WorkoutTemplate.exercises` uses `through="TemplateExercise"`, and `WorkoutSession.exercises` uses `through="SessionExercise"`. The intermediary models keep the `position` field, the targets, and (for sessions) the sets. The original research recommended plain foreign-key row models only; that recommendation is superseded.
- **How the two sides are used.** The many-to-many accessor (`template.exercises`, `exercise.templates`) answers relationship questions, such as "which templates use this exercise?". Ordered display and editing go through the intermediary rows (`template.items.select_related("exercise")`, ordered by `position`), because the position, targets, and sets live there. Order by the intermediary's `position` explicitly rather than relying on the intermediary's `Meta.ordering` being applied to the many-to-many accessor.
- **Duplicate prevention.** A `UniqueConstraint` on `(template, exercise)` and on `(session, exercise)` prevents the same exercise from appearing twice in one template or session (decided after review). It also means each session has at most one entry per exercise, which keeps previous-performance matching unambiguous.
- **`order_with_respect_to` adds a hidden column.** It adds an `_order` column plus `get_X_order()`/`set_X_order()` methods, and "`order_with_respect_to` and `ordering` cannot be used together" ([options](https://docs.djangoproject.com/en/6.1/ref/models/options/#order-with-respect-to)). An explicit `position = PositiveIntegerField()` with `Meta.ordering = ["position"]` is easier to see, query, and test. It also doubles as the **set number** used for previous-performance matching (§3).

**`on_delete` behavior**

- **The options (from the 6.1 docs and source):**
  - `CASCADE` deletes the referencing objects.
  - `PROTECT` raises `ProtectedError`.
  - `RESTRICT` raises `RestrictedError`, **but** "deletion of the referenced object is allowed if it also references a different object that is being deleted in the same operation, but via a CASCADE relationship."
  - 6.1 adds database-level `DB_CASCADE`, `DB_SET_NULL`, and `DB_SET_DEFAULT`, which do not send signals.
  - Sources: [fields](https://docs.djangoproject.com/en/6.1/ref/models/fields/#django.db.models.ForeignKey.on_delete), [deletion.py](https://github.com/django/django/blob/stable/6.1.x/django/db/models/deletion.py), [6.1 notes](https://docs.djangoproject.com/en/6.1/releases/6.1/).
- **Important for account deletion: use `RESTRICT`, not `PROTECT`.** In the 6.1 source, `PROTECT` raises whenever referencing rows exist. Consider deleting a user:
  1. The user's custom `Exercise` rows are collected through `CASCADE`.
  2. Those exercises are referenced by the user's `SessionExercise` rows.
  3. With `PROTECT` on `SessionExercise.exercise`, the delete fails, even though those rows are being deleted in the same cascade.

  `RESTRICT` checks only at the end of collection and allows this case ([deletion.py](https://github.com/django/django/blob/stable/6.1.x/django/db/models/deletion.py)). `RESTRICT` still blocks deleting a lone custom exercise that has history, which is the archive trigger (§6).
- **Foreign keys are indexed automatically.** The 6.1 source sets `db_index=True` by default ([related.py](https://github.com/django/django/blob/stable/6.1.x/django/db/models/fields/related.py)).

**Constraints**

- **`CheckConstraint` syntax in 6.1.** The signature is `CheckConstraint(*, condition, name, violation_error_code=None, violation_error_message=None)`. `check=` was deprecated in 5.1 and **removed in 6.0** ([constraints](https://docs.djangoproject.com/en/6.1/ref/models/constraints/#checkconstraint), [6.0 notes](https://docs.djangoproject.com/en/6.1/releases/6.0/), [constraints.py](https://github.com/django/django/blob/stable/6.1.x/django/db/models/constraints.py)).
- **Functional and partial unique constraints.**
  - Functional: `UniqueConstraint(Lower("name"), "category", name=...)`. Partial: `UniqueConstraint(fields=["user"], condition=Q(...), name=...)`.
  - Adding expressions or a condition creates a unique *index*.
  - `nulls_distinct` defaults to the database's behavior, which is NULLs-distinct on most backends ([constraints](https://docs.djangoproject.com/en/6.1/ref/models/constraints/#uniqueconstraint)).
  - In 6.1, SQLite's backend features include `supports_partial_indexes` and `supports_expression_indexes` (base features, not overridden in the SQLite features file).
- **What a database constraint can't enforce here.**
  - **Built-ins don't conflict with each other through a per-owner constraint.** Built-in exercises have `owner = NULL`, and NULLs are distinct, so a `(Lower(name), owner)` constraint does **not** stop two built-ins from sharing a name. A second partial constraint handles that.
  - **A custom name that matches a built-in name** is a rule *across* rows with different `owner` values. A unique index cannot express it, so it **must be validated in the form**.
- **ModelForm validation can skip constraints.** `UniqueConstraint.validate()` returns early, skipping validation, when a referenced field is in `exclude`. ModelForms exclude fields that aren't on the form, such as `owner` ([constraints.py](https://github.com/django/django/blob/stable/6.1.x/django/db/models/constraints.py), [validating objects](https://docs.djangoproject.com/en/6.1/ref/models/instances/#validating-objects)). The exercise form's `clean_name()` must run the check itself, or the database will raise `IntegrityError`.

**Copying a template into a session**

- `bulk_create()` doesn't call `save()` or send `pre_save`/`post_save` signals ([querysets](https://docs.djangoproject.com/en/6.1/ref/models/querysets/#bulk-create)). That is fine for creating empty set rows.
- Wrap the copy in `transaction.atomic()` so a failure leaves no partial session ([transactions](https://docs.djangoproject.com/en/6.1/topics/db/transactions/)).

### Recommended approach

Use explicit row models with integer `position`. Store ranges as `min`/`max` columns (a single value means min = max) with `CheckConstraint`s. Copy values into the session rows at start. A minimal **sketch**:

```python
# SKETCH ONLY — names and lengths to be finalized in the PRD
class Exercise(models.Model):
    owner = models.ForeignKey(AUTH_USER_MODEL, null=True, blank=True,
                              on_delete=models.CASCADE, related_name="custom_exercises")  # NULL = built-in
    name = models.CharField(max_length=100)
    muscle_group = models.CharField(max_length=30, choices=MuscleGroup.choices)
    equipment = models.CharField(max_length=30, choices=Equipment.choices)
    description = models.TextField(blank=True)
    is_archived = models.BooleanField(default=False)
    class Meta:
        constraints = [
            models.UniqueConstraint(Lower("name"), "owner", name="exercise_name_ci_per_owner"),
            models.UniqueConstraint(Lower("name"), condition=Q(owner__isnull=True),
                                    name="exercise_name_ci_builtin"),
        ]
    # Form clean_name(): reject if Exercise.objects.filter(Q(owner=None) | Q(owner=user),
    #   name__iexact=name).exclude(pk=instance.pk).exists()   (cross-row rule; see findings)

class WorkoutTemplate(models.Model):
    user = models.ForeignKey(AUTH_USER_MODEL, on_delete=models.CASCADE, related_name="templates")
    name = models.CharField(max_length=100)
    exercises = models.ManyToManyField(Exercise, through="TemplateExercise",
                                       related_name="templates")   # many-to-many

class TemplateExercise(models.Model):
    template = models.ForeignKey(WorkoutTemplate, on_delete=models.CASCADE, related_name="items")
    exercise = models.ForeignKey(Exercise, on_delete=models.RESTRICT)  # delete only when unreferenced (decided)
    position = models.PositiveIntegerField()
    set_count = models.PositiveSmallIntegerField(validators=[MinValueValidator(1)])
    rep_min = models.PositiveSmallIntegerField(validators=[MinValueValidator(1)])
    rep_max = models.PositiveSmallIntegerField(validators=[MinValueValidator(1)])
    rpe_min = models.DecimalField(max_digits=3, decimal_places=1, null=True, blank=True)
    rpe_max = models.DecimalField(max_digits=3, decimal_places=1, null=True, blank=True)
    class Meta:
        ordering = ["position"]
        constraints = [
            models.UniqueConstraint(fields=["template", "exercise"], name="tpl_no_duplicate_exercise"),
            models.CheckConstraint(condition=Q(rep_min__lte=F("rep_max")), name="tpl_rep_range_valid"),
            models.CheckConstraint(
                condition=Q(rpe_min__isnull=True, rpe_max__isnull=True)
                | Q(rpe_min__isnull=False, rpe_max__isnull=False, rpe_min__lte=F("rpe_max")),
                name="tpl_rpe_range_valid"),
        ]

class WorkoutSession(models.Model):
    user = models.ForeignKey(AUTH_USER_MODEL, on_delete=models.CASCADE, related_name="sessions")
    name = models.CharField(max_length=100)              # copied from template (or "Workout")
    started_at = models.DateTimeField(default=timezone.now)
    finished_at = models.DateTimeField(null=True, blank=True)   # NULL = active
    exercises = models.ManyToManyField(Exercise, through="SessionExercise",
                                       related_name="workout_sessions")   # many-to-many
    class Meta:
        constraints = [
            models.UniqueConstraint(fields=["user"], condition=Q(finished_at__isnull=True),
                                    name="one_active_session_per_user"),
        ]

class SessionExercise(models.Model):
    session = models.ForeignKey(WorkoutSession, on_delete=models.CASCADE, related_name="items")
    exercise = models.ForeignKey(Exercise, on_delete=models.RESTRICT)   # NOT PROTECT (account deletion)
    position = models.PositiveIntegerField()
    rep_min / rep_max / rpe_min / rpe_max  # copied snapshot, nullable for empty sessions, same CheckConstraints
    class Meta:
        ordering = ["position"]
        constraints = [
            models.UniqueConstraint(fields=["session", "exercise"], name="session_no_duplicate_exercise"),
        ]

class SessionSet(models.Model):
    session_exercise = models.ForeignKey(SessionExercise, on_delete=models.CASCADE, related_name="sets")
    position = models.PositiveIntegerField()             # = set number; renumber 1..n after add/remove
    weight = models.DecimalField(max_digits=6, decimal_places=2, null=True, blank=True,
                                 validators=[MinValueValidator(Decimal("0"))])
    reps = models.PositiveSmallIntegerField(null=True, blank=True, validators=[MinValueValidator(1)])
    rpe = models.DecimalField(max_digits=3, decimal_places=1, null=True, blank=True)
    completed = models.BooleanField(default=False)
    video = models.FileField(upload_to=video_upload_to, blank=True)
    class Meta:
        ordering = ["position"]
        constraints = [
            models.CheckConstraint(condition=Q(weight__isnull=True) | Q(weight__gte=0), name="set_weight_nonneg"),
            models.CheckConstraint(condition=Q(reps__isnull=True) | Q(reps__gte=1), name="set_reps_positive"),
            models.CheckConstraint(condition=Q(completed=False) | Q(weight__isnull=False, reps__isnull=False),
                                   name="completed_set_has_weight_and_reps"),
        ]
```

Notes on the sketch:

- **Field ranges.** `DecimalField(max_digits=6, decimal_places=2)` allows 0.00–9999.99 lb (§8). The RPE precision `(3, 1)` assumes 0.5 steps; that is still to be settled (see "Details to Settle").
- **Relationship summary.** One-to-many: user → templates, user → sessions, user → custom exercises, template → template exercises, session → session exercises, session exercise → sets. Many-to-many: templates ↔ exercises (through `TemplateExercise`) and sessions ↔ exercises (through `SessionExercise`).
- **Archived exercises in templates (decided after review).** Archiving never changes workout history. A template that contains an archived exercise cannot be started until that exercise is removed or replaced; the Start action shows a clear message naming the archived exercise.
- **Archive instead of delete (decided in Session 4).** In the delete view, check whether any `SessionExercise` **or** `TemplateExercise` references the exercise. If either does, set `is_archived = True`; otherwise delete it permanently. `RESTRICT` on both foreign keys is the safety net, and it still allows account deletion because the user's templates and sessions are deleted in the same cascade. `RESTRICT` is the safety net that turns a missed check into an error rather than lost history. Exercise pickers filter `is_archived=False`.
- **Copy on start.** First refuse to start if any template exercise is archived (see above). Then, inside `transaction.atomic()`:
  1. Create the session with the template's name.
  2. For each template item (`select_related("exercise")`), create a `SessionExercise` with copied position and targets.
  3. `bulk_create` `set_count` empty `SessionSet` rows with positions 1..n.

  Catch `IntegrityError` from `one_active_session_per_user`, which enforces §5 at the database level, and redirect to the active session.
- **Reordering.** The up and down buttons swap `position` with the neighbor in one transaction. Don't put a unique constraint on `(parent, position)`: SQLite does not support deferrable unique constraints ([constraints](https://docs.djangoproject.com/en/6.1/ref/models/constraints/#deferrable)), so a swap would temporarily violate it.

### Design decisions supported by the research

- **Course requirement:** both one-to-many relationships (foreign keys) and many-to-many relationships (`ManyToManyField` with explicit intermediary models) are demonstrated.
- **§1:** Templates versus sessions, copy on start, and template edits that don't change history (the session stores its own copied targets).
- **§2:** Planned set count, rep and RPE single values or ranges, and automatically generated set rows.
- **§4:** The database guarantees that a completed set has valid weight and reps; forms show friendly errors.
- **§5:** One active session, enforced by a partial unique constraint.
- **§6:** Built-in plus private exercises, case-insensitive unique names (constraint plus form check), archive instead of delete, and archived exercises blocking a template from starting until removed or replaced.
- **§8:** Two-decimal, non-negative weights.
- **§13:** Up and down reordering through `position`.

---

## 6. Previous-Performance Lookups and PR Calculations

### Research question

How can StrengthTrack fetch previous performance for every exercise on the workout screen without N+1 queries? It also covers how to compute personal records on demand so edits and deletes are reflected, how SQLite stores and compares decimals, and how to decide on the provisional new-PR badge.

### Source links

- QuerySet API (`select_related`, `prefetch_related`, `Prefetch`, `distinct`): https://docs.djangoproject.com/en/6.1/ref/models/querysets/
- Query expressions (`Subquery`, `OuterRef`, `Exists`, `ExpressionWrapper`, `F`): https://docs.djangoproject.com/en/6.1/ref/models/expressions/
- Conditional expressions (`Case`, `When`): https://docs.djangoproject.com/en/6.1/ref/models/conditional-expressions/
- Aggregation (`aggregate`, `values().annotate()`, `filter=` on aggregates, `order_by()` and GROUP BY): https://docs.djangoproject.com/en/6.1/topics/db/aggregation/
- Model Meta `indexes`: https://docs.djangoproject.com/en/6.1/ref/models/options/#indexes
- Django SQLite notes, "Decimal handling": https://docs.djangoproject.com/en/6.1/ref/databases/#sqlite-decimal-handling
- Django SQLite backend source (`register_adapter(decimal.Decimal, str)`, `get_decimalfield_converter`): https://github.com/django/django/blob/stable/6.1.x/django/db/backends/sqlite3/base.py , https://github.com/django/django/blob/stable/6.1.x/django/db/backends/sqlite3/operations.py
- SQLite type affinity: https://www.sqlite.org/datatype3.html#type_affinity
- SQLite arithmetic (integer division): https://www.sqlite.org/lang_expr.html

### Key findings

**Avoiding N+1 queries**

- **`select_related` versus `prefetch_related`.** `select_related` joins single-valued relations into the same query. `prefetch_related` runs one extra query per relation and joins in Python.
- **`Prefetch(..., queryset=..., to_attr=...)` gives a filtered, ordered list.** For example, completed sets ordered by position.
- **Filtering a prefetched relation again bypasses the cache.** Calling `.filter()` on a prefetched manager runs a new query, so use `to_attr` ([querysets](https://docs.djangoproject.com/en/6.1/ref/models/querysets/#prefetch-related)).

**Finding the latest previous session**

- **`Subquery` with `OuterRef` and a `[:1]` slice** returns "latest related row" values per outer row ([expressions](https://docs.djangoproject.com/en/6.1/ref/models/expressions/#subquery-expressions)). `Exists` is cheaper when only presence matters.

**Aggregates**

- `aggregate(Max(...))` returns a dict.
- `values("reps").annotate(Max("weight"))` groups by reps.
- Explicit `order_by()` fields leak into GROUP BY, so end with `.order_by()`. Default `Meta.ordering` is not applied to GROUP BY queries ([aggregation](https://docs.djangoproject.com/en/6.1/topics/db/aggregation/#interaction-with-order-by)).

**Expressions in the ORM**

- `ExpressionWrapper(..., output_field=...)` is needed for mixed-type arithmetic, and it does "not perform any database-level casting" ([expressions](https://docs.djangoproject.com/en/6.1/ref/models/expressions/#expressionwrapper-expressions)).
- SQLite does integer arithmetic "if both operands are integers" ([SQLite](https://www.sqlite.org/lang_expr.html)). So `F("reps") / 30` evaluates to `0` for 2–10 reps. An ORM Epley needs `Value(30.0)` or `Cast`, which is an easy trap.

**Decimals in SQLite**

- **Storage.** Django declares `DecimalField` columns as `decimal` and adapts Python `Decimal` to `str` ([base.py](https://github.com/django/django/blob/stable/6.1.x/django/db/backends/sqlite3/base.py)). SQLite gives a `decimal` column NUMERIC affinity and converts well-formed numeric text to INTEGER or REAL ([SQLite affinity](https://www.sqlite.org/datatype3.html#type_affinity)). Django's docs confirm: "SQLite has no real decimal internal type. Decimal values are internally converted to the REAL data type" ([databases](https://docs.djangoproject.com/en/6.1/ref/databases/#sqlite-decimal-handling)).
- **Reading values back.** Django's converter rebuilds a `Decimal` with 15 significant digits and **quantizes plain column values** to `decimal_places`. Aggregate results (such as `Max`) are converted to `Decimal` but **not** quantized ([operations.py](https://github.com/django/django/blob/stable/6.1.x/django/db/backends/sqlite3/operations.py)).
- **Precision.** For pound weights with two decimal places, 15 significant digits is far more than needed. Comparisons such as `weight > X` and `Max` are reliable, but do arithmetic like Epley in Python with `Decimal`.

**Indexes**

- Foreign keys are indexed by default. `Meta.indexes = [models.Index(fields=[...])]` adds composite indexes ([options](https://docs.djangoproject.com/en/6.1/ref/models/options/#indexes)).

### Recommended approach

**Rules used below**

- **Completed session:** `finished_at IS NOT NULL`. This automatically excludes the active session.
- **"Contains that exercise":** has at least one completed (checked) set of that exercise (decided after review). Because an exercise can appear only once per session, there is never more than one entry to choose from.
- **Order:** by `started_at` descending.

**Previous performance for one exercise.** Used by single-row htmx re-renders and the history panel. It takes two small indexed queries:

```python
# SKETCH
def previous_performance(user, exercise):
    prev = (SessionExercise.objects
            .filter(session__user=user, session__finished_at__isnull=False,
                    exercise=exercise, sets__completed=True)
            .select_related("session")
            .order_by("-session__started_at", "-session__pk")
            .first())
    if prev is None:
        return None, {}
    by_number = {s.position: s for s in prev.sets.filter(completed=True)}
    return prev.session, by_number      # template shows "—" when a position is missing
```

**Whole workout screen.** About 3 queries in total, however many exercises there are:

```python
# SKETCH
latest_prev = (SessionExercise.objects
    .filter(session__user=user, session__finished_at__isnull=False,
            exercise=OuterRef("exercise"), sets__completed=True)
    .order_by("-session__started_at", "-session__pk")
    .values("pk")[:1])
items = (session.items.select_related("exercise")
         .annotate(prev_se_id=Subquery(latest_prev))
         .prefetch_related(Prefetch("sets", queryset=SessionSet.objects.order_by("position"))))
prev_sets = (SessionSet.objects
    .filter(session_exercise_id__in=[i.prev_se_id for i in items if i.prev_se_id], completed=True)
    .select_related("session_exercise__session"))
# group prev_sets in Python by (session_exercise_id, position)
```

**Last five sessions (history panel).** Use the same filter, then `.distinct().order_by("-session__started_at")[:5]` plus `Prefetch("sets", queryset=SessionSet.objects.filter(completed=True).order_by("position"), to_attr="completed_sets")`.

**Personal records: compute in Python from one query.** This is simpler than the ORM-only alternative and exact with `Decimal`. A personal app has at most a few thousand sets per exercise.

```python
# SKETCH
def compute_records(user, exercise, exclude_session=None):
    rows = (SessionSet.objects
            .filter(completed=True, session_exercise__exercise=exercise,
                    session_exercise__session__user=user,
                    session_exercise__session__finished_at__isnull=False)
            .values_list("weight", "reps"))
    heaviest, most_reps, best_e1rm, by_reps = None, None, None, {}
    for w, r in rows:
        most_reps = r if most_reps is None else max(most_reps, r)      # zero weight counts here
        if w > 0:                                                       # weight-based records
            heaviest = w if heaviest is None else max(heaviest, w)
            if 1 <= r <= 12:
                by_reps[r] = max(by_reps.get(r, w), w)
            e = w if r == 1 else (w * (1 + Decimal(r) / 30) if r <= 10 else None)
            if e is not None:
                best_e1rm = e if best_e1rm is None else max(best_e1rm, e)
    return {"heaviest": heaviest, "most_reps": most_reps, "by_reps": by_reps, "e1rm": best_e1rm}
```

- **ORM alternative**, if ever needed:
  - `qs.aggregate(heaviest=Max("weight", filter=Q(weight__gt=0)), most_reps=Max("reps"))`
  - `qs.filter(weight__gt=0, reps__lte=12).values("reps").annotate(best=Max("weight")).order_by()`
  - Quantize aggregate `Decimal`s to `0.01` before comparing or displaying.
  - Epley in SQL needs `Case`/`When` plus float division and gains nothing here. Not recommended.
- **Display.** Round e1RM for display only, for example to one decimal place, and label it "Estimated 1RM" (§7).

**Provisional new-PR badge (§7).**

Decided after review: the first qualifying set establishes a PR, and later badges must beat both the official record and earlier qualifying sets in the active session.

1. When a set is checked in the active session, call `compute_records()`. It only reads finished sessions, so it returns the *official* records from before this session.
2. Fold in the **earlier** completed sets of the same exercise in the active session, applying the same rules as `compute_records()`. "Earlier" means **the order in which sets were checked** (decided in Session 4), so each set needs a stored check order, such as a `completed_at` timestamp or a per-session counter set when the checkmark is tapped. Badges are recalculated whenever a set is edited or unchecked.
3. Show the badge if the set **strictly exceeds** the combined value for any one record type, or if no value exists yet for that record type (the first qualifying set establishes a PR):
   - `most_reps` (any weight)
   - `heaviest` (weight > 0)
   - `by_reps[reps]` (weight > 0 and 1 ≤ reps ≤ 12)
   - `best_e1rm` (weight > 0 and reps ≤ 10)
4. Ties do not qualify.
5. Records become official automatically once `finished_at` is set, because they are computed and never stored. Edits and deletes are reflected the same way (§5, §7).

**Indexes.** Start with the automatic foreign-key indexes. If history or previous-performance queries ever feel slow, add `models.Index(fields=["user", "finished_at", "started_at"])` on `WorkoutSession`. Don't add any up front (Guiding Principle). Use SQLite's `EXPLAIN QUERY PLAN` or Django's `QuerySet.explain()` to check ([querysets](https://docs.djangoproject.com/en/6.1/ref/models/querysets/#explain)).

### Design decisions supported by the research

- **§3:** Per-exercise lookup across templates; corresponding set number through `position`; previous session date; last five sessions; completed sets and sessions only; a dash when missing.
- **§5:** Records and previous performance reflect edits and deletes, because nothing is stored.
- **§7:** Every record type, the Epley rules, zero-weight handling, strictly-exceeds comparisons, the provisional badge, and records official only after finishing.
- **§8:** Weights stored exactly as entered; SQLite REAL storage is precise enough at two decimals, and Django returns quantized `Decimal`s.
- **§12:** SQLite.

---

## Summary of Recommendations

1. **Video playback:** Django 6.1 has no Range/206 support, and iOS requires it. Write one small view helper that serves single byte ranges (206, `Content-Range`, `Accept-Ranges`, 416) and falls back to a 200 `FileResponse`.
2. **Video uploads:** keep the default upload settings, since large files already go to a temp file and `DATA_UPLOAD_MAX_MEMORY_SIZE` ignores file parts. In the form, validate the extension (`FileExtensionValidator`), `size <= 100 × 1024 × 1024` bytes, and `ftyp` at byte offset 4. Reject files that fail with a clear message.
3. **Video storage:** set `MEDIA_ROOT` to a git-ignored `private_media/`. Never route it, never use `FieldFile.url`, use UUID filenames, and return 404 to non-owners.
4. **Video file cleanup:** a `post_delete` receiver plus `transaction.on_commit` deletes files. Use Python-level `CASCADE`, never `DB_CASCADE`. Delete the old file explicitly on replace or remove.
5. **Accounts:** `User(AbstractUser)` with `username = None` and `USERNAME_FIELD = "email"`, created before the first migration. Lowercase emails in the manager, forms, and `save()`, plus `unique=True`. Override `get_by_natural_key` to lowercase the input. Subclass `UserAdmin`.
6. **Login settings:** built-in `LoginView`, POST-only `LogoutView`, and `PasswordChangeView`; `SESSION_COOKIE_AGE = 30 days`; the four default password validators; `LoginRequiredMiddleware` as a safety net.
7. **Account deletion:** a form that checks the password, then `logout()`, then `user.delete()`.
8. **htmx:** **htmx 2.0.11, vendored** in `static/`. CSRF through `hx-headers` on `<body>`. **No django-htmx.** Use Django 6.0+ built-in template partials, and add a meta config so 422 validation responses swap.
9. **htmx patterns:** autosave uses `hx-swap="none"` with an out-of-band "Saved" or error element; checking a set swaps the whole row; give inputs stable `id`s.
10. **Bootstrap:** **5.3.9, vendored** (CSS plus `bootstrap.bundle.min.js`, which includes Popper). Add the viewport meta tag. Build the set row with `.row.g-1` and default-size inputs with `px-1`, using `inputmode="decimal"`/`"numeric"` and no `type="number"`. Bottom nav uses `.fixed-bottom` with body padding.
11. **Models:** `ManyToManyField(through=...)` for templates ↔ exercises and sessions ↔ exercises, with the `position` field on the intermediary models (no `order_with_respect_to`). Unique constraints prevent duplicate exercises in a template or session. Ranges stored as min/max with `CheckConstraint(condition=...)`. `SessionExercise.exercise` uses **`RESTRICT`**, not `PROTECT`. A partial unique constraint enforces one active session. Copy-on-start runs in `transaction.atomic()`.
12. **Exercise names:** two `UniqueConstraint`s (per owner, and among built-ins) plus a form check for custom-versus-built-in name clashes.
13. **Queries:** previous performance via `Subquery`/`OuterRef` plus one set query for the workout screen, or a two-query helper for a single exercise. Compute PRs in Python from one `values_list` query using `Decimal`. Add no extra indexes until measured.

**Recommended dependencies:** none beyond Django. htmx 2.0.11 and Bootstrap 5.3.9 are vendored static files, not Python packages. Ruff is already a dev dependency.

## Open Questions: Resolved After Review

The user reviewed this research on December 3, 2026 and decided:

1. **htmx version:** htmx 2.0.11.
2. **Size limit units:** 100 × 1024 × 1024 bytes (104,857,600 bytes).
3. **Old MOV files without `ftyp`:** reject them with a clear validation message.
4. **Session expiry:** a fixed 30-day login duration (Django's default `SESSION_SAVE_EVERY_REQUEST = False`).
5. **Which session counts as "previous":** the most recent completed session containing at least one checked set of that exercise. Duplicate exercises within the same template or session are not allowed.
6. **PR badge details:** the first qualifying set establishes a PR. Later badges require beating both the official record and earlier qualifying sets in the active session. Records become official only when the workout is finished.
7. **Archived exercises in templates:** archived exercises preserve workout history. A template containing an archived exercise must have it removed or replaced before the template can be started.
8. **"Previous" column format:** compact, such as `225 × 5 @8`. Omit the RPE part when RPE was not recorded.

**Correction after review:** the application must demonstrate both one-to-many and many-to-many relationships. Topic 5 now uses `ManyToManyField` with explicit intermediary models for templates ↔ exercises and sessions ↔ exercises, keeping the `position` fields and all other approved requirements.

**Resolved at the start of Session 4 (UI prototyping):**

- A custom exercise can be permanently deleted only if no workout history or template references it; otherwise it is archived. `TemplateExercise.exercise` therefore uses `RESTRICT` instead of `CASCADE`.
- "Earlier qualifying sets" for provisional PR badges means the order in which sets were checked. Badges are recalculated when sets are edited or unchecked.

## Items Not Verified

- An official Apple page newer than the 2016 archived guide stating the byte-range requirement. The WebKit bug comments that agree with it are secondary.
- That all iPhone MOV and MP4 recordings begin with an `ftyp` box. The ISO/IEC 14496-12 text itself (paywalled).
- iOS Safari zooming the page when an input with a font under 16px gets focus (widely reported; no Apple primary source found).
- Whether htmx 2 processes out-of-band elements in error responses it does not swap. The recommendation avoids depending on this by configuring 422 to swap.
- Browser support for HEVC-encoded MOV playback on non-Apple browsers was not researched (outside the approved scope).
