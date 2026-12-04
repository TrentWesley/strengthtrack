import shutil
import struct
import tempfile
from pathlib import Path

from django.contrib.auth import get_user_model
from django.core.files.uploadedfile import SimpleUploadedFile
from django.test import TestCase, override_settings
from django.urls import reverse

from training.forms import (
    MAX_VIDEO_BYTES,
    VIDEO_FORMAT_ERROR,
    VIDEO_SIZE_ERROR,
    VideoForm,
)
from training.models import Exercise
from training.services import add_exercise, add_set, start_empty_session

User = get_user_model()
PASSWORD = "squat-bench-dead-2026"
HTMX = {"HX-Request": "true"}


def ftyp(major, *compatible, size=None, tail=b"\x00\x00\x00\x08free" + b"x" * 64):
    """Bytes that start like an MP4/MOV file: an ``ftyp`` box, then more data."""
    body = b"ftyp" + major + b"\x00\x00\x02\x00" + b"".join(compatible)
    box_size = 4 + len(body) if size is None else size
    return struct.pack(">I", box_size) + body + tail


MP4 = ftyp(b"isom", b"isom", b"iso2", b"mp41")
MOV = ftyp(b"qt  ", b"qt  ")


class VideoMediaTestCase(TestCase):
    """Runs each test against its own temporary MEDIA_ROOT."""

    def setUp(self):
        media = tempfile.mkdtemp()
        self.addCleanup(shutil.rmtree, media, ignore_errors=True)
        override = override_settings(MEDIA_ROOT=media)
        override.enable()
        self.addCleanup(override.disable)
        self.media = Path(media)

    def stored_files(self):
        return sorted(p for p in self.media.rglob("*") if p.is_file())


class UploadValidationTests(VideoMediaTestCase):
    def setUp(self):
        super().setUp()
        self.user = User.objects.create_user("lifter@example.com", PASSWORD)
        self.client.force_login(self.user)
        self.session = start_empty_session(self.user)
        item = add_exercise(
            self.session, Exercise.objects.get(name="Barbell Bench Press")
        )
        self.set1 = item.sets.get()
        self.set2 = add_set(item)

    def upload(self, session_set, name, content):
        url = reverse(
            "training:set-video-upload", args=[self.session.pk, session_set.pk]
        )
        return self.client.post(
            url, {"video": SimpleUploadedFile(name, content)}, headers=HTMX
        )

    def test_uploads_are_validated_on_the_server_and_stored_privately(self):
        # A valid MP4 (any case of extension) and a valid MOV are stored under
        # a random UUID name, never the user's filename.
        self.assertEqual(self.upload(self.set1, "My Lift.MP4", MP4).status_code, 200)
        self.assertEqual(self.upload(self.set2, "clip.mov", MOV).status_code, 200)
        self.set1.refresh_from_db()
        self.set2.refresh_from_db()
        self.assertRegex(self.set1.video.name, r"^videos/[0-9a-f]{32}\.mp4$")
        self.assertRegex(self.set2.video.name, r"^videos/[0-9a-f]{32}\.mov$")
        self.assertEqual((self.media / self.set1.video.name).read_bytes(), MP4)
        self.assertEqual((self.media / self.set2.video.name).read_bytes(), MOV)
        stored = self.stored_files()
        self.assertEqual(len(stored), 2)
        self.assertFalse(any("Lift" in p.name or "clip" in p.name for p in stored))

        # Refused uploads: a clear message, nothing written, and the existing
        # video on the set is neither replaced nor deleted.
        refused = [
            ("notes.txt", MP4, VIDEO_FORMAT_ERROR),  # wrong extension
            ("video", MP4, VIDEO_FORMAT_ERROR),  # no extension
            ("fake.mp4", b"hello, this is a text file" * 4, VIDEO_FORMAT_ERROR),
            ("brand.mp4", ftyp(b"abcd", b"efgh"), VIDEO_FORMAT_ERROR),  # unknown
            ("audio.mp4", ftyp(b"M4A ", b"M4A "), VIDEO_FORMAT_ERROR),  # audio
            ("tiny.mp4", ftyp(b"isom", size=12), VIDEO_FORMAT_ERROR),  # box < 16
            ("huge.mp4", ftyp(b"isom", size=10**6), VIDEO_FORMAT_ERROR),  # > file
            ("short.mp4", b"\x00\x00\x00\x18ftyp", VIDEO_FORMAT_ERROR),  # cut off
            ("empty.mp4", b"", "The submitted file is empty."),
        ]
        for name, content, message in refused:
            with self.subTest(name):
                response = self.upload(self.set1, name, content)
                self.assertEqual(response.status_code, 422)
                self.assertContains(response, message, status_code=422)
                self.set1.refresh_from_db()
                self.assertRegex(self.set1.video.name, r"\.mp4$")
                self.assertEqual(self.stored_files(), stored)

        # The size limit is checked before anything is read or written: a file
        # reporting one byte over 100 MB is refused, exactly 100 MB is fine.
        def form_for(size):
            upload = SimpleUploadedFile("big.mp4", MP4)
            upload.size = size
            return VideoForm(files={"video": upload})

        over = form_for(MAX_VIDEO_BYTES + 1)
        self.assertFalse(over.is_valid())
        self.assertEqual(over.errors["video"], [VIDEO_SIZE_ERROR])
        self.assertTrue(form_for(MAX_VIDEO_BYTES).is_valid())
        self.assertEqual(MAX_VIDEO_BYTES, 104_857_600)

        # No file at all.
        url = reverse("training:set-video-upload", args=[self.session.pk, self.set1.pk])
        self.assertEqual(self.client.post(url, {}, headers=HTMX).status_code, 422)
        self.assertEqual(self.stored_files(), stored)
        self.set1.refresh_from_db()
        self.assertRegex(self.set1.video.name, r"\.mp4$")
