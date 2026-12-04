import datetime
from decimal import Decimal
from unittest import mock

from django.contrib.auth import get_user_model
from django.core.files.base import ContentFile
from django.core.files.uploadedfile import SimpleUploadedFile
from django.db import DatabaseError, transaction
from django.db.models import QuerySet
from django.urls import reverse

from training.models import Exercise, SessionExercise, SessionSet, WorkoutSession
from training.services import (
    SessionError,
    add_exercise,
    add_set,
    attach_video,
    delete_completed_workout,
    discard_session,
    finish_session,
    remove_set,
    remove_video,
    save_set_field,
    start_empty_session,
    toggle_set,
)

from .test_history_edit import edit_post
from .test_video_upload import MP4, VideoMediaTestCase

User = get_user_model()
PASSWORD = "squat-bench-dead-2026"
JAN1 = datetime.datetime(2026, 1, 1, 18, tzinfo=datetime.UTC)


class VideoCleanupTests(VideoMediaTestCase):
    def setUp(self):
        super().setUp()
        self.alice = User.objects.create_user("alice@example.com", PASSWORD)
        self.bob = User.objects.create_user("bob@example.com", PASSWORD)
        self.client.force_login(self.alice)
        self.bench = Exercise.objects.get(name="Barbell Bench Press")

    # ---- helpers

    def give_video(self, session_set, tag):
        """Store a video for a set directly; return its path on disk."""
        session_set.video.save(f"{tag}.mp4", ContentFile(MP4))
        return self.media / session_set.video.name

    def upload(self):
        return SimpleUploadedFile("lift.mp4", MP4)

    def path(self, session_set):
        session_set.refresh_from_db()
        return self.media / session_set.video.name if session_set.video else None

    def finished(self, user, n_sets):
        session = WorkoutSession.objects.create(
            user=user,
            name="Done",
            started_at=JAN1,
            finished_at=JAN1 + datetime.timedelta(hours=1),
            check_counter=n_sets,
        )
        item = SessionExercise.objects.create(
            session=session, exercise=self.bench, position=1
        )
        return [
            SessionSet.objects.create(
                session_exercise=item,
                position=n,
                weight=Decimal(100),
                reps=5,
                is_completed=True,
                completed_order=n,
            )
            for n in range(1, n_sets + 1)
        ]

    def log(self, session_set):
        save_set_field(session_set, "weight", Decimal(100))
        save_set_field(session_set, "reps", 5)
        toggle_set(session_set)

    def edit_rows(self, session):
        return [
            {
                "id": item.pk,
                "exercise": item.exercise_id,
                "sets": [
                    {"id": s.pk, "weight": "100", "reps": "5", "done": True}
                    for s in item.sets.all()
                ],
            }
            for item in session.items.order_by("position")
        ]

    # ---- the test

    def test_files_are_deleted_only_after_commit_and_kept_otherwise(self):
        on_commit = self.captureOnCommitCallbacks
        (bobs_set,) = self.finished(self.bob, 1)
        bobs_file = self.give_video(bobs_set, "bob")

        session = start_empty_session(self.alice)
        item = add_exercise(session, self.bench)
        s1 = item.sets.get()
        s2, s3, s4, s5 = (add_set(item) for _ in range(4))

        with self.subTest("replace deletes the old file after commit"):
            old = self.give_video(s1, "s1")
            with on_commit(execute=True):
                attach_video(s1, self.upload())
            self.assertFalse(old.exists())
            self.assertTrue(self.path(s1).exists())

        with self.subTest("remove deletes the file after commit"):
            v2 = self.give_video(s2, "s2")
            with on_commit(execute=True):
                remove_video(s2)
            self.assertFalse(v2.exists())
            self.assertIsNone(self.path(s2))

        with self.subTest("removing a set deletes its video"):
            v3 = self.give_video(s3, "s3")
            with on_commit(execute=True):
                remove_set(s3, confirmed=True)
            self.assertFalse(v3.exists())

        v4 = self.give_video(s4, "s4")
        with self.subTest("a rolled-back deletion keeps the file"):
            with on_commit(execute=True):
                try:
                    with transaction.atomic():
                        SessionSet.objects.get(pk=s4.pk).delete()
                        raise RuntimeError("roll back")
                except RuntimeError:
                    pass
            self.assertTrue(v4.exists())
            self.assertEqual(self.path(s4), v4)

        with self.subTest("a failed database update removes the new file"):
            before = self.stored_files()
            with (
                mock.patch.object(QuerySet, "update", side_effect=DatabaseError),
                on_commit(execute=True),
                self.assertRaises(DatabaseError),
            ):
                attach_video(s4, self.upload())
            self.assertEqual(self.stored_files(), before)
            self.assertEqual(self.path(s4), v4)

        with self.subTest("a stale replace or remove never wins"):
            stale = SessionSet.objects.get(pk=s4.pk)  # still sees v4
            with on_commit(execute=True):
                attach_video(SessionSet.objects.get(pk=s4.pk), self.upload())
            newer = self.path(s4)
            before = self.stored_files()
            with on_commit(execute=True), self.assertRaises(SessionError):
                attach_video(stale, self.upload())
            with on_commit(execute=True), self.assertRaises(SessionError):
                remove_video(stale)
            self.assertEqual(self.stored_files(), before)
            self.assertEqual(self.path(s4), newer)

        with self.subTest("finishing deletes videos of unchecked sets only"):
            v5 = self.give_video(s5, "s5")
            self.log(SessionSet.objects.get(pk=s1.pk))
            self.log(SessionSet.objects.get(pk=s4.pk))
            stale = SessionSet.objects.get(pk=s4.pk)  # loaded while active
            with on_commit(execute=True):
                finish_session(session)
            self.assertFalse(v5.exists())
            self.assertTrue(self.path(s1).exists())
            self.assertTrue(self.path(s4).exists())

        with self.subTest("a replace can't slip in after the workout finished"):
            before = self.stored_files()
            with on_commit(execute=True), self.assertRaises(SessionError):
                attach_video(stale, self.upload())
            self.assertEqual(self.stored_files(), before)

        with self.subTest("discarding deletes the workout's videos"):
            active = start_empty_session(self.alice)
            vd = self.give_video(add_exercise(active, self.bench).sets.get(), "d")
            with on_commit(execute=True):
                discard_session(active)
            self.assertFalse(vd.exists())

        edit = reverse("training:history-edit", args=[session.pk])
        k1, k4 = self.path(s1), self.path(s4)
        with self.subTest("Cancel, unsaved actions, and refused saves keep videos"):
            rows = self.edit_rows(session)
            rows[0]["sets"][0]["remove"] = True  # s1
            rows[0]["sets"][1]["remove_video"] = True  # s4
            with on_commit(execute=True):
                self.assertEqual(self.client.get(edit).status_code, 200)
                data = edit_post("Done", rows)
                response = self.client.post(edit, data | {"action": "addset:0"})
                self.assertEqual(response.status_code, 200)
                rows[0]["sets"][1]["weight"] = "abc"
                response = self.client.post(edit, edit_post("Done", rows))
                self.assertEqual(response.status_code, 422)
            self.assertTrue(k1.exists() and k4.exists())
            self.assertEqual((self.path(s1), self.path(s4)), (k1, k4))

        w1, w2 = self.finished(self.alice, 2)
        vw1, vw2 = self.give_video(w1, "w1"), self.give_video(w2, "w2")
        with self.subTest("Save Changes deletes marked videos and removed sets'"):
            rows[0]["sets"][1]["weight"] = "100"
            with on_commit(execute=True):
                response = self.client.post(edit, edit_post("Done", rows))
            self.assertEqual(response.status_code, 302)
            self.assertFalse(k1.exists())  # its set was removed
            self.assertFalse(k4.exists())  # its video was marked
            self.assertTrue(SessionSet.objects.filter(pk=s4.pk).exists())
            self.assertIsNone(self.path(s4))
            self.assertTrue(vw1.exists() and vw2.exists())  # other workout

        with self.subTest("deleting a completed workout deletes its videos"):
            with on_commit(execute=True):
                delete_completed_workout(w1.session_exercise.session)
            self.assertFalse(vw1.exists() or vw2.exists())

        with self.subTest("deleting the account deletes every video, and only theirs"):
            (w3,) = self.finished(self.alice, 1)
            v3x = self.give_video(w3, "w3")
            active = start_empty_session(self.alice)
            va = self.give_video(add_exercise(active, self.bench).sets.get(), "a")
            with on_commit(execute=True):
                self.alice.delete()
            self.assertFalse(v3x.exists() or va.exists())

        # Nothing orphaned: only Bob's video is left on disk.
        self.assertEqual(self.stored_files(), [bobs_file])
