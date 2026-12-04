"""Regular (non-TDD) tests for Phase 8: the video sheet, buttons, and rules."""

import datetime
import logging
import re
from decimal import Decimal
from unittest import mock

from django.contrib.auth import get_user_model
from django.core.files.base import ContentFile
from django.core.files.uploadedfile import SimpleUploadedFile
from django.urls import reverse

from training.models import Exercise, SessionExercise, SessionSet, WorkoutSession
from training.services import (
    COMPLETED_REMOVE_ERROR,
    COMPLETED_REPLACE_ERROR,
    add_exercise,
    add_set,
    remove_video,
    start_empty_session,
)

from .test_history_edit import edit_post
from .test_video_upload import MP4, VideoMediaTestCase

User = get_user_model()
PASSWORD = "squat-bench-dead-2026"
HTMX = {"HX-Request": "true"}
JAN1 = datetime.datetime(2026, 1, 1, 18, tzinfo=datetime.UTC)


class VideoUiTestCase(VideoMediaTestCase):
    def setUp(self):
        super().setUp()
        self.user = User.objects.create_user("lifter@example.com", PASSWORD)
        self.client.force_login(self.user)
        self.bench = Exercise.objects.get(name="Barbell Bench Press")

    def give_video(self, session_set):
        session_set.video.save("v.mp4", ContentFile(MP4))
        return session_set

    def finished(self, user=None, n_sets=2, exercise=None, name="Done"):
        session = WorkoutSession.objects.create(
            user=user or self.user,
            name=name,
            started_at=JAN1,
            finished_at=JAN1 + datetime.timedelta(hours=1),
            check_counter=n_sets,
        )
        item = SessionExercise.objects.create(
            session=session, exercise=exercise or self.bench, position=1
        )
        for n in range(1, n_sets + 1):
            SessionSet.objects.create(
                session_exercise=item,
                position=n,
                weight=Decimal(100),
                reps=5,
                is_completed=True,
                completed_order=n,
            )
        return session

    def url(self, name, session_set):
        session = session_set.session_exercise.session
        return reverse(f"training:{name}", args=[session.pk, session_set.pk])


class ActiveWorkoutVideoTests(VideoUiTestCase):
    def setUp(self):
        super().setUp()
        self.session = start_empty_session(self.user)
        item = add_exercise(self.session, self.bench)
        self.plain = item.sets.get()
        self.with_video = self.give_video(add_set(item))

    def test_set_rows_show_whether_a_video_is_attached(self):
        page = self.client.get(
            reverse("training:session-detail", args=[self.session.pk])
        )
        self.assertContains(page, "Add video for set 1")
        self.assertContains(page, 'class="st-icon-btn st-vid has-video"')
        self.assertContains(page, "Watch video for set 2")
        self.assertContains(page, self.url("set-video-sheet", self.plain))
        self.assertContains(page, 'id="video-sheet"')
        self.assertContains(page, "(and any videos on them)")

    def test_sheet_offers_play_replace_and_remove(self):
        response = self.client.get(
            self.url("set-video-sheet", self.with_video), headers=HTMX
        )
        self.assertContains(response, f'src="{self.url("set-video", self.with_video)}"')
        self.assertContains(response, "playsinline")
        self.assertContains(response, 'accept=".mp4,.mov,video/mp4,video/quicktime"')
        self.assertContains(response, 'hx-encoding="multipart/form-data"')
        self.assertContains(response, "hx-disabled-elt")  # no double submits
        self.assertContains(response, "Uploading…")
        self.assertContains(response, "Replace video")
        self.assertContains(response, "Delete this video?")
        empty = self.client.get(self.url("set-video-sheet", self.plain), headers=HTMX)
        self.assertContains(empty, "Upload video")
        self.assertNotContains(empty, "<video")
        self.assertNotContains(empty, "Remove video")

    def test_upload_and_remove_update_only_the_sheet_and_the_button(self):
        upload = SimpleUploadedFile("lift.mp4", MP4)
        response = self.client.post(
            self.url("set-video-upload", self.plain), {"video": upload}, headers=HTMX
        )
        self.assertEqual(response.status_code, 200)
        body = response.text
        self.assertIn(f'id="video-btn-{self.plain.pk}"', body)
        self.assertIn('hx-swap-oob="true"', body)
        self.assertNotIn('name="weight"', body)  # typed inputs are never replaced
        self.assertNotIn("<html", body)

        response = self.client.post(
            self.url("set-video-remove", self.with_video), headers=HTMX
        )
        self.assertEqual(response.status_code, 200)
        self.assertIn("Add video for set 2", response.text)
        self.with_video.refresh_from_db()
        self.assertFalse(self.with_video.video)

    def test_a_set_with_only_a_video_needs_confirmation_to_remove(self):
        url = reverse("training:set-remove", args=[self.session.pk, self.with_video.pk])
        response = self.client.post(url, headers=HTMX)
        self.assertContains(response, "has recorded values or a video")
        self.assertTrue(SessionSet.objects.filter(pk=self.with_video.pk).exists())

    def test_video_endpoints_are_private_and_need_the_right_method(self):
        bob = User.objects.create_user("bob@example.com", PASSWORD)
        bobs = self.give_video(self.finished(user=bob).items.get().sets.first())
        upload = SimpleUploadedFile("lift.mp4", MP4)
        for name in ("set-video", "set-video-sheet"):
            with self.subTest(name):
                self.assertEqual(self.client.get(self.url(name, bobs)).status_code, 404)
        for name in ("set-video-upload", "set-video-remove"):
            with self.subTest(name):
                url = self.url(name, bobs)
                self.assertEqual(
                    self.client.post(url, {"video": upload}).status_code, 404
                )
                self.assertEqual(self.client.get(url).status_code, 405)
        # A set addressed through another session (even the user's own) is 404.
        other = self.finished()
        url = reverse("training:set-video-sheet", args=[other.pk, self.plain.pk])
        self.assertEqual(self.client.get(url).status_code, 404)
        bobs.refresh_from_db()
        self.assertTrue(bobs.video)


class CompletedWorkoutVideoTests(VideoUiTestCase):
    def setUp(self):
        super().setUp()
        self.session = self.finished()
        self.first, self.second = self.session.items.get().sets.order_by("position")
        self.give_video(self.second)

    def test_detail_page_attaches_or_plays_only(self):
        page = self.client.get(
            reverse("training:history-detail", args=[self.session.pk])
        )
        self.assertContains(page, "Add video for set 1")
        self.assertContains(page, "Watch video for set 2")
        attach = self.client.get(self.url("set-video-sheet", self.first), headers=HTMX)
        self.assertContains(attach, "Upload video")
        play = self.client.get(self.url("set-video-sheet", self.second), headers=HTMX)
        self.assertContains(play, "<video")
        self.assertNotContains(play, "Replace video")
        self.assertNotContains(play, "Delete this video?")
        self.assertContains(play, "use Edit on the workout")

        # Attaching to a set without a video saves at once.
        upload = SimpleUploadedFile("lift.mp4", MP4)
        self.client.post(self.url("set-video-upload", self.first), {"video": upload})
        self.first.refresh_from_db()
        self.assertTrue(self.first.video)

    def test_completed_videos_are_replaced_or_removed_only_in_edit_mode(self):
        name = self.second.video.name
        upload = SimpleUploadedFile("lift.mp4", MP4)
        response = self.client.post(
            self.url("set-video-upload", self.second), {"video": upload}
        )
        self.assertContains(response, COMPLETED_REPLACE_ERROR, status_code=422)
        response = self.client.post(self.url("set-video-remove", self.second))
        self.assertContains(response, COMPLETED_REMOVE_ERROR, status_code=422)
        self.second.refresh_from_db()
        self.assertEqual(self.second.video.name, name)
        self.assertEqual(len(self.stored_files()), 1)

    def test_staged_video_removal_survives_actions_and_refused_saves(self):
        url = reverse("training:history-edit", args=[self.session.pk])
        page = self.client.get(url)
        self.assertContains(page, 'name="set-1-remove_video"')  # only set 2
        self.assertNotContains(page, 'name="set-0-remove_video"')
        rows = [
            {
                "id": self.session.items.get().pk,
                "exercise": self.bench.pk,
                "sets": [
                    {"id": self.first.pk, "weight": "100", "reps": "5", "done": True},
                    {
                        "id": self.second.pk,
                        "weight": "100",
                        "reps": "5",
                        "done": True,
                        "remove_video": True,
                    },
                ],
            }
        ]
        action = self.client.post(url, edit_post("Done", rows) | {"action": "addset:0"})
        self.assertContains(action, 'name="set-1-remove_video" checked')
        rows[0]["sets"][0]["weight"] = "abc"
        refused = self.client.post(url, edit_post("Done", rows))
        self.assertContains(
            refused, 'name="set-1-remove_video" checked', status_code=422
        )
        self.second.refresh_from_db()
        self.assertTrue(self.second.video)

    def test_history_cards_count_videos_only_when_there_are_some(self):
        self.finished(name="No videos")
        response = self.client.get(reverse("training:history"))
        self.assertContains(response, "2 sets · 1 h 0 min · 1 video<", count=1)
        self.give_video(self.first)
        row = Exercise.objects.get(name="Barbell Row")
        SessionExercise.objects.create(session=self.session, exercise=row, position=2)
        response = self.client.get(
            reverse("training:history"), {"exercise": self.bench.pk}
        )
        self.assertContains(response, "· 2 videos")
        self.assertEqual(len(re.findall(r"· \d+ videos?<", response.text)), 1)


class FileDeletionFailureTests(VideoUiTestCase):
    def test_a_failed_file_delete_is_logged_not_raised(self):
        session = start_empty_session(self.user)
        session_set = self.give_video(add_exercise(session, self.bench).sets.get())
        with (
            mock.patch(
                "django.core.files.storage.FileSystemStorage.delete",
                side_effect=OSError("disk busy"),
            ),
            self.assertLogs("training.services", logging.ERROR) as logs,
            self.captureOnCommitCallbacks(execute=True),
        ):
            remove_video(session_set)
        self.assertIn("Could not delete video file", logs.output[0])
        session_set.refresh_from_db()
        self.assertFalse(session_set.video)  # the committed change stands
