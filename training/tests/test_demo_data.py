import datetime
from io import StringIO

from django.contrib.auth import get_user_model
from django.core.files.base import ContentFile
from django.core.management import CommandError, call_command
from django.utils import timezone

from training.management.commands.seed_demo import DEMO_EMAIL, DEMO_PASSWORD
from training.models import (
    Exercise,
    SessionExercise,
    SessionSet,
    WorkoutSession,
    WorkoutTemplate,
)
from training.services import (
    official_records,
    previous_performance,
    start_session,
    toggle_set,
)

from .test_video_upload import MP4, VideoMediaTestCase

User = get_user_model()


def snapshot(user):
    """Everything a user owns, as comparable values."""
    return {
        "templates": list(
            WorkoutTemplate.objects.filter(user=user).values_list("pk", "name")
        ),
        "exercises": list(
            Exercise.objects.filter(owner=user).values_list("pk", "name")
        ),
        "sessions": list(
            WorkoutSession.objects.filter(user=user).values_list(
                "pk", "name", "started_at", "finished_at"
            )
        ),
        "sets": list(
            SessionSet.objects.filter(session_exercise__session__user=user)
            .order_by("pk")
            .values_list("pk", "weight", "reps", "rpe", "is_completed", "video")
        ),
    }


class SeedDemoTests(VideoMediaTestCase):
    def seed(self, *args):
        out = StringIO()
        call_command("seed_demo", *args, stdout=out)
        return out.getvalue()

    def test_seed_demo_is_repeatable_and_never_touches_other_accounts(self):
        on_commit = self.captureOnCommitCallbacks
        bench = Exercise.objects.get(name="Barbell Bench Press")

        # Someone else's real account and data, including a video.
        alice = User.objects.create_user("alice@example.com", "alice-pass-2026")
        WorkoutTemplate.objects.create(user=alice, name="Alice Plan")
        Exercise.objects.create(
            owner=alice, name="Alice Curl", muscle_group="biceps", equipment="dumbbell"
        )
        start = timezone.now() - datetime.timedelta(days=2)
        session = WorkoutSession.objects.create(
            user=alice,
            name="Alice Push",
            started_at=start,
            finished_at=start + datetime.timedelta(hours=1),
            check_counter=1,
        )
        item = SessionExercise.objects.create(
            session=session, exercise=bench, position=1
        )
        alices_set = SessionSet.objects.create(
            session_exercise=item,
            position=1,
            weight=135,
            reps=5,
            is_completed=True,
            completed_order=1,
        )
        alices_set.video.save("a.mp4", ContentFile(MP4))
        alices_file = self.media / alices_set.video.name
        alice_before = snapshot(alice)
        active = first_run = None  # set by the first run

        with self.subTest("an account that merely uses the demo email is refused"):
            owner = User.objects.create_user(DEMO_EMAIL, "their-own-pass-2026")
            WorkoutTemplate.objects.create(user=owner, name="Their Plan")
            before = snapshot(owner)
            for args in ((), ("--reset",)):
                with self.assertRaises(CommandError):
                    self.seed(*args)
            owner.refresh_from_db()
            self.assertTrue(owner.check_password("their-own-pass-2026"))
            self.assertEqual(snapshot(owner), before)
            owner.delete()

        with self.subTest("first run creates a usable demo account"):
            output = self.seed()
            self.assertIn(DEMO_EMAIL, output)
            self.assertIn(DEMO_PASSWORD, output)
            demo = User.objects.get(email=DEMO_EMAIL)
            self.assertTrue(
                self.client.login(username=DEMO_EMAIL, password=DEMO_PASSWORD)
            )

            templates = WorkoutTemplate.objects.filter(user=demo)
            self.assertEqual(
                sorted(templates.values_list("name", flat=True)),
                ["Legs", "Pull", "Push"],
            )
            for template in templates:
                self.assertGreaterEqual(template.items.count(), 3)

            finished = WorkoutSession.objects.filter(
                user=demo, finished_at__isnull=False
            )
            self.assertGreaterEqual(finished.count(), 10)
            first = finished.order_by("started_at").first().started_at
            last = finished.order_by("started_at").last().finished_at
            self.assertGreaterEqual((last - first).days, 21)  # several weeks
            self.assertLess(last, timezone.now())
            for workout in finished:
                self.assertTrue(
                    SessionSet.objects.filter(
                        session_exercise__session=workout, is_completed=True
                    ).exists(),
                    workout.name,
                )
            self.assertFalse(
                WorkoutSession.objects.filter(
                    user=demo, finished_at__isnull=True
                ).exists()
            )
            self.assertFalse(
                SessionSet.objects.filter(session_exercise__session__user=demo)
                .exclude(video="")
                .exists()
            )

            first_run = snapshot(demo)
            # Previous performance and personal records have something to show.
            push = templates.get(name="Push")
            active = start_session(demo, push)
            previous = previous_performance(demo, active)
            for item in active.items.all():
                self.assertIn(item.exercise_id, previous, item.exercise.name)
            self.assertTrue(official_records(demo, bench))

        with self.subTest("a plain rerun changes nothing"):
            # The demo user changed things since: an active workout with a
            # checked set and a video.
            self.assertIsNotNone(active, "the first run produced no demo account")
            demo_set = active.items.first().sets.first()
            demo_set.weight, demo_set.reps = 100, 5
            demo_set.save()
            toggle_set(demo_set)
            demo_set.video.save("d.mp4", ContentFile(MP4))
            demo_file = self.media / demo_set.video.name
            changed = snapshot(demo)
            with on_commit(execute=True):
                output = self.seed()
            self.assertIn("--reset", output)
            self.assertEqual(snapshot(demo), changed)
            self.assertTrue(demo_file.exists())

        with self.subTest("--reset refreshes only the demo account"):
            with on_commit(execute=True):
                self.seed("--reset")
            self.assertEqual(User.objects.get(email=DEMO_EMAIL).pk, demo.pk)
            second_run = snapshot(demo)
            for key in ("templates", "exercises", "sessions", "sets"):
                self.assertEqual(len(second_run[key]), len(first_run[key]), key)
            self.assertEqual(
                sorted(name for _, name in second_run["templates"]),
                ["Legs", "Pull", "Push"],
            )
            self.assertFalse(demo_file.exists())
            self.assertTrue(
                self.client.login(username=DEMO_EMAIL, password=DEMO_PASSWORD)
            )

        # Alice's account, data, and video were never touched.
        self.assertEqual(snapshot(alice), alice_before)
        self.assertTrue(alices_file.exists())
        self.assertEqual(self.stored_files(), [alices_file])
