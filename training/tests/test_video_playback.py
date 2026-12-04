from django.contrib.auth import get_user_model
from django.core.files.base import ContentFile
from django.http import StreamingHttpResponse
from django.urls import reverse

from training.models import Exercise, SessionSet
from training.services import add_exercise, add_set, start_empty_session
from training.views import FileRange

from .test_video_upload import MOV, MP4, VideoMediaTestCase

User = get_user_model()
PASSWORD = "squat-bench-dead-2026"
DATA = (MP4 + bytes(range(256)) * 4)[:1000]  # a known 1,000-byte file


class PlaybackTests(VideoMediaTestCase):
    def setUp(self):
        super().setUp()
        self.alice = User.objects.create_user("alice@example.com", PASSWORD)
        self.bob = User.objects.create_user("bob@example.com", PASSWORD)
        self.client.force_login(self.alice)
        self.session = start_empty_session(self.alice)
        item = add_exercise(
            self.session, Exercise.objects.get(name="Barbell Bench Press")
        )
        self.mp4_set = item.sets.get()
        self.mov_set = add_set(item)
        self.bare_set = add_set(item)
        self.attach(self.mp4_set, "a.mp4", DATA)
        self.attach(self.mov_set, "b.mov", MOV)
        self.bob_session = start_empty_session(self.bob)

    def attach(self, session_set, name, content):
        session_set.video.save(name, ContentFile(content))

    def url(self, session_set, session=None):
        session = session or self.session
        return reverse("training:set-video", args=[session.pk, session_set.pk])

    def get(self, session_set, range_header=None, **kwargs):
        headers = {"Range": range_header} if range_header else {}
        return self.client.get(self.url(session_set, **kwargs), headers=headers)

    def body(self, response):
        """The streamed body (video responses must never be read into memory)."""
        self.assertTrue(response.streaming, "response is not streamed")
        return b"".join(response.streaming_content)

    def test_playback_is_private_and_supports_byte_ranges(self):
        # The owner gets the whole file, streamed, with private headers.
        with self.subTest("whole file"):
            response = self.get(self.mp4_set)
            self.assertEqual(response.status_code, 200)
            self.assertTrue(response.streaming)
            self.assertEqual(self.body(response), DATA)
            self.assertEqual(response["Content-Type"], "video/mp4")
            self.assertEqual(response["Content-Length"], "1000")
            self.assertEqual(response["Accept-Ranges"], "bytes")
            self.assertEqual(response["Cache-Control"], "private, no-store")
            self.assertEqual(response["X-Content-Type-Options"], "nosniff")
            self.assertEqual(self.get(self.mov_set)["Content-Type"], "video/quicktime")

        # Single byte ranges: 206 with Content-Range, streamed.
        ranges = [
            ("bytes=0-99", 0, 99),
            ("bytes=900-", 900, 999),  # open-ended
            ("bytes=-50", 950, 999),  # the last 50 bytes
            ("bytes=990-5000", 990, 999),  # end past the file is clamped
            ("bytes=5-5", 5, 5),
        ]
        for header, first, last in ranges:
            with self.subTest(header):
                response = self.get(self.mp4_set, header)
                self.assertEqual(response.status_code, 206)
                self.assertTrue(response.streaming)
                self.assertEqual(
                    response["Content-Range"], f"bytes {first}-{last}/1000"
                )
                self.assertEqual(response["Content-Length"], str(last - first + 1))
                self.assertEqual(self.body(response), DATA[first : last + 1])
                self.assertEqual(response["Accept-Ranges"], "bytes")
                self.assertEqual(response["Cache-Control"], "private, no-store")

        # Unsatisfiable ranges: 416 with the file size.
        for header in ("bytes=1000-", "bytes=-0", "bytes=500-100"):
            with self.subTest(header):
                response = self.get(self.mp4_set, header)
                self.assertEqual(response.status_code, 416)
                self.assertEqual(response["Content-Range"], "bytes */1000")

        # Ranges this view doesn't handle are ignored: the whole file, 200.
        for header in ("bytes=0-1,5-6", "items=0-5", "bytes=abc"):
            with self.subTest(header):
                response = self.get(self.mp4_set, header)
                self.assertEqual(response.status_code, 200)
                self.assertEqual(self.body(response), DATA)

        # Anyone else learns nothing: 404, never a file.
        with self.subTest("privacy"):
            self.assertEqual(self.get(self.bare_set).status_code, 404)  # no video
            self.assertEqual(
                self.get(self.mp4_set, session=self.bob_session).status_code, 404
            )  # mismatched session
            missing = reverse("training:set-video", args=[self.session.pk, 999999])
            self.assertEqual(self.client.get(missing).status_code, 404)
            stored = SessionSet.objects.get(pk=self.mp4_set.pk).video.name
            for path in (f"/private_media/{stored}", f"/media/{stored}", f"/{stored}"):
                with self.subTest(path):
                    self.assertEqual(self.client.get(path).status_code, 404)

            self.client.force_login(self.bob)
            self.assertEqual(self.get(self.mp4_set).status_code, 404)
            self.assertEqual(self.get(self.mp4_set, "bytes=0-99").status_code, 404)

            self.client.logout()
            response = self.get(self.mp4_set)
            self.assertEqual(response.status_code, 302)
            self.assertTrue(response["Location"].startswith(reverse("accounts:login")))

    def test_missing_file_on_disk_is_404_not_an_error(self):
        (self.media / self.mp4_set.video.name).unlink()
        self.client.raise_request_exception = False
        self.assertEqual(self.get(self.mp4_set).status_code, 404)
        self.assertEqual(self.get(self.mp4_set, "bytes=0-99").status_code, 404)

    def test_range_stream_closes_the_file_however_it_ends(self):
        storage = self.mp4_set.video.storage
        for consumed in (0, 1):  # never started; stopped part-way
            with self.subTest(consumed=consumed):
                handle = storage.open(self.mp4_set.video.name, "rb")
                response = StreamingHttpResponse(FileRange(handle, 0, 1000))
                chunks = iter(response.streaming_content)
                for _ in range(consumed):
                    next(chunks)
                response.close()  # as the server does when the client leaves
                self.assertTrue(handle.closed)
