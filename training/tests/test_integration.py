"""Phase 9 integration tests: a whole training cycle through HTTP, and a walk
over every URL checking that one user can never reach another user's data."""

import datetime
from decimal import Decimal

from django.contrib.auth import get_user_model
from django.core.files.base import ContentFile
from django.urls import get_resolver, reverse
from django.utils import timezone

from training.models import (
    Exercise,
    SessionExercise,
    SessionSet,
    WorkoutSession,
    WorkoutTemplate,
)
from training.services import add_exercise, start_empty_session

from .test_demo_data import snapshot
from .test_history_edit import edit_post
from .test_template_validation import editor_data, row
from .test_video_upload import MP4, VideoMediaTestCase

User = get_user_model()
PASSWORD = "squat-bench-dead-2026"
HTMX = {"HX-Request": "true"}


class FullTrainingCycleTests(VideoMediaTestCase):
    def sets(self, session):
        return list(
            SessionSet.objects.filter(session_exercise__session=session).order_by(
                "session_exercise__position", "position"
            )
        )

    def log(self, session, session_set, weight, reps):
        url = reverse("training:set-update", args=[session.pk, session_set.pk])
        for field, value in (("weight", weight), ("reps", reps)):
            response = self.client.post(url, {field: value}, headers=HTMX)
            self.assertEqual(response.status_code, 200)
        url = reverse("training:set-check", args=[session.pk, session_set.pk])
        return self.client.post(url, headers=HTMX)

    def test_register_plan_train_review_edit_and_delete(self):
        bench = Exercise.objects.get(name="Barbell Bench Press")
        barbell_row = Exercise.objects.get(name="Barbell Row")

        # Register (and land logged in on the Workout tab).
        response = self.client.post(
            reverse("accounts:register"),
            {
                "email": "New.Lifter@Example.com",
                "password1": PASSWORD,
                "password2": PASSWORD,
            },
            follow=True,
        )
        self.assertEqual(response.status_code, 200)
        user = User.objects.get(email="new.lifter@example.com")
        self.assertEqual(response.wsgi_request.user, user)

        # Build a template.
        response = self.client.post(
            reverse("training:template-create"),
            editor_data(
                "Push Day",
                [row(bench, sets="2", reps=("5", "8")), row(barbell_row, sets="2")],
            ),
        )
        self.assertEqual(response.status_code, 302)
        template = WorkoutTemplate.objects.get(user=user)
        self.assertEqual(
            list(
                template.exercises.values_list("name", flat=True).order_by(
                    "template_items__position"
                )
            ),
            ["Barbell Bench Press", "Barbell Row"],
        )

        # Start, log, check, and finish (the second row set stays unchecked).
        start = reverse("training:session-start", args=[template.pk])
        self.assertEqual(self.client.post(start).status_code, 302)
        first = WorkoutSession.objects.get(user=user, finished_at__isnull=True)
        b1, b2, r1, _r2 = self.sets(first)
        self.log(first, b1, "200", "5")
        self.log(first, b2, "205", "5")
        self.log(first, r1, "135", "8")
        response = self.client.post(reverse("training:session-finish", args=[first.pk]))
        self.assertEqual(response.status_code, 302)
        first.refresh_from_db()
        self.assertIsNotNone(first.finished_at)
        self.assertEqual(len(self.sets(first)), 3)  # the unchecked set is gone
        # Date the first workout yesterday, so the next one is clearly later.
        yesterday = timezone.now() - datetime.timedelta(days=1)
        WorkoutSession.objects.filter(pk=first.pk).update(
            started_at=yesterday, finished_at=yesterday + datetime.timedelta(hours=1)
        )

        # Next workout: previous performance per set, then a PR badge.
        self.client.post(start)
        second = WorkoutSession.objects.get(user=user, finished_at__isnull=True)
        page = self.client.get(reverse("training:session-detail", args=[second.pk]))
        self.assertContains(page, "200 × 5")
        self.assertContains(page, "205 × 5")
        s1 = self.sets(second)[0]
        response = self.log(second, s1, "215", "5")
        self.assertContains(response, "New PR")
        self.client.post(reverse("training:session-finish", args=[second.pk]))
        detail = reverse("training:exercise-detail", args=[bench.pk])
        self.assertContains(self.client.get(detail), "215")

        # History: filter by exercise and search by name.
        history = reverse("training:history")
        response = self.client.get(history, {"exercise": barbell_row.pk})
        self.assertEqual(list(response.context["page"]), [first])
        response = self.client.get(history, {"q": "push"})
        self.assertEqual(len(response.context["page"]), 2)

        # Edit the first workout: rename and correct a set, saved in one go.
        b1, b2, r1 = self.sets(first)
        rows = [
            {
                "id": b1.session_exercise_id,
                "exercise": bench.pk,
                "sets": [
                    {"id": b1.pk, "weight": "200", "reps": "6", "done": True},
                    {"id": b2.pk, "weight": "205", "reps": "5", "done": True},
                ],
            },
            {
                "id": r1.session_exercise_id,
                "exercise": barbell_row.pk,
                "sets": [{"id": r1.pk, "weight": "135", "reps": "8", "done": True}],
            },
        ]
        edit = reverse("training:history-edit", args=[first.pk])
        response = self.client.post(edit, edit_post("Push Day (fixed)", rows))
        self.assertEqual(response.status_code, 302)
        first.refresh_from_db()
        b1.refresh_from_db()
        self.assertEqual((first.name, b1.reps), ("Push Day (fixed)", 6))

        # Delete the second workout: the 215 record goes with it.
        response = self.client.post(
            reverse("training:history-delete", args=[second.pk])
        )
        self.assertEqual(response.status_code, 302)
        self.assertFalse(WorkoutSession.objects.filter(pk=second.pk).exists())
        self.assertNotContains(self.client.get(detail), "215")
        self.assertContains(self.client.get(detail), "205")


# Every URL that takes an object id, and which of Bob's objects to put in it.
# A new URL that isn't listed here (or in NO_ID_URLS) fails the test.
ID_URLS = {
    "template-edit": ("template",),
    "template-delete": ("template",),
    "template-move": ("template",),
    "session-start": ("template",),
    "session-detail": ("active",),
    "session-rename": ("active",),
    "session-finish": ("active",),
    "session-discard": ("active",),
    "session-exercise-picker": ("active",),
    "session-exercise-add": ("active",),
    "set-update": ("active", "set"),
    "set-check": ("active", "set"),
    "set-remove": ("active", "set"),
    "session-set-add": ("active", "item"),
    "session-exercise-move": ("active", "item"),
    "session-exercise-remove": ("active", "item"),
    "set-video": ("active", "set"),
    "set-video-sheet": ("active", "set"),
    "set-video-remove": ("active", "set"),
    "set-video-upload": ("active", "set"),
    "history-detail": ("finished",),
    "history-edit": ("finished",),
    "history-delete": ("finished",),
    "exercise-detail": ("exercise",),
    "exercise-edit": ("exercise",),
    "exercise-history": ("exercise",),
    "exercise-delete": ("exercise",),
    "exercise-restore": ("exercise",),
}
NO_ID_URLS = {
    "home",
    "accounts:login",
    "accounts:logout",
    "accounts:register",
    "accounts:account",
    "accounts:password-change",
    "accounts:delete",
    "training:workout",
    "training:history",
    "training:template-create",
    "training:session-start-empty",
    "training:exercises",
    "training:exercise-create",
}
OPEN_URLS = {"accounts:login", "accounts:register"}


def app_url_names():
    names = set()
    for pattern in get_resolver().url_patterns:
        namespace = getattr(pattern, "namespace", None)
        if namespace == "admin":
            continue
        for inner in getattr(pattern, "url_patterns", [pattern]):
            names.add(f"{namespace}:{inner.name}" if namespace else inner.name)
    return names


class EveryUrlIsPrivateTests(VideoMediaTestCase):
    def setUp(self):
        super().setUp()
        bench = Exercise.objects.get(name="Barbell Bench Press")
        self.alice = User.objects.create_user("alice@example.com", PASSWORD)
        self.bob = User.objects.create_user("bob@example.com", PASSWORD)
        bob = self.bob
        template = WorkoutTemplate.objects.create(user=bob, name="Bob Plan")
        exercise = Exercise.objects.create(
            owner=bob, name="Bob Curl", muscle_group="biceps", equipment="dumbbell"
        )
        start = timezone.now() - datetime.timedelta(days=1)
        finished = WorkoutSession.objects.create(
            user=bob,
            name="Bob Done",
            started_at=start,
            finished_at=start + datetime.timedelta(hours=1),
            check_counter=1,
        )
        SessionSet.objects.create(
            session_exercise=SessionExercise.objects.create(
                session=finished, exercise=bench, position=1
            ),
            position=1,
            weight=Decimal(100),
            reps=5,
            is_completed=True,
            completed_order=1,
        )
        active = start_empty_session(bob)
        item = add_exercise(active, bench)
        bobs_set = item.sets.get()
        bobs_set.video.save("bob.mp4", ContentFile(MP4))
        self.bobs_file = self.media / bobs_set.video.name
        self.objects = {
            "template": template,
            "exercise": exercise,
            "finished": finished,
            "active": active,
            "item": item,
            "set": bobs_set,
        }
        self.alices_active = start_empty_session(self.alice)

    def url(self, name, session=None):
        kinds = ID_URLS[name]
        ids = [self.objects[kind].pk for kind in kinds]
        if session is not None:
            ids[0] = session.pk
        return reverse(f"training:{name}", args=ids)

    def test_the_url_list_is_fully_covered(self):
        listed = {f"training:{name}" for name in ID_URLS} | NO_ID_URLS
        self.assertEqual(app_url_names(), listed)

    def test_another_users_objects_are_404_on_every_url(self):
        before = snapshot(self.bob)
        self.client.force_login(self.alice)
        for name, kinds in ID_URLS.items():
            urls = [self.url(name)]
            if len(kinds) == 2:  # Bob's row through Alice's own workout
                urls.append(self.url(name, session=self.alices_active))
            for url in urls:
                for method in ("get", "post"):
                    with self.subTest(name=name, url=url, method=method):
                        response = getattr(self.client, method)(url, headers=HTMX)
                        self.assertIn(response.status_code, (404, 405))
                with self.subTest(name=name, url=url, check="some method is 404"):
                    statuses = {
                        self.client.get(url).status_code,
                        self.client.post(url).status_code,
                    }
                    self.assertIn(404, statuses)
        self.assertEqual(snapshot(self.bob), before)
        self.assertTrue(self.bobs_file.exists())

    def test_logged_out_requests_go_to_login(self):
        login = reverse("accounts:login")
        urls = [self.url(name) for name in ID_URLS] + [
            reverse(name) for name in NO_ID_URLS - OPEN_URLS
        ]
        for url in urls:
            with self.subTest(url=url):
                response = self.client.get(url)
                self.assertEqual(response.status_code, 302)
                self.assertTrue(response["Location"].startswith(login))
        for name in OPEN_URLS:
            with self.subTest(name=name):
                self.assertEqual(self.client.get(reverse(name)).status_code, 200)
