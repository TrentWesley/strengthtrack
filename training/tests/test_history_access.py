import datetime
from decimal import Decimal

from django.contrib.auth import get_user_model
from django.test import TestCase
from django.urls import reverse

from training.models import Exercise, SessionExercise, SessionSet, WorkoutSession
from training.services import add_exercise, start_empty_session

from .test_history_edit import edit_post

User = get_user_model()
PASSWORD = "squat-bench-dead-2026"
JAN1 = datetime.datetime(2026, 1, 1, 18, tzinfo=datetime.UTC)
HTMX = {"HX-Request": "true"}


class HistoryPrivacyTests(TestCase):
    def setUp(self):
        self.alice = User.objects.create_user("alice@example.com", PASSWORD)
        self.bob = User.objects.create_user("bob@example.com", PASSWORD)
        self.client.force_login(self.alice)
        self.bench = Exercise.objects.get(name="Barbell Bench Press")
        self.bob_press = Exercise.objects.create(
            owner=self.bob, name="Bob Press", muscle_group="chest", equipment="barbell"
        )
        self.mine = self.finished(self.alice, "Alice Push", [self.bench])
        self.bobs = self.finished(self.bob, "Bob Secret", [self.bench, self.bob_press])
        self.active = start_empty_session(self.alice)
        self.active.name = "Alice Active"
        self.active.save()
        add_exercise(self.active, self.bench)

    def finished(self, user, name, exercises):
        session = WorkoutSession.objects.create(
            user=user,
            name=name,
            started_at=JAN1,
            finished_at=JAN1 + datetime.timedelta(hours=1),
            check_counter=len(exercises),
        )
        for position, exercise in enumerate(exercises, start=1):
            item = SessionExercise.objects.create(
                session=session, exercise=exercise, position=position
            )
            SessionSet.objects.create(
                session_exercise=item,
                position=1,
                weight=Decimal(100),
                reps=5,
                is_completed=True,
                completed_order=position,
            )
        return session

    def snapshot(self):
        return (
            list(WorkoutSession.objects.order_by("pk").values()),
            list(SessionExercise.objects.order_by("pk").values()),
            list(SessionSet.objects.order_by("pk").values()),
        )

    def form_rows(self, session):
        return [
            {
                "id": item.pk,
                "exercise": item.exercise_id,
                "sets": [
                    {"id": s.pk, "weight": "90", "reps": "5", "done": True}
                    for s in item.sets.all()
                ],
            }
            for item in session.items.order_by("position")
        ]

    def test_history_shows_and_touches_only_your_finished_workouts(self):
        history = reverse("training:history")
        for params in ({}, {"q": "Secret"}, {"exercise": self.bob_press.pk}):
            with self.subTest(params=params):
                response = self.client.get(history, params)
                self.assertEqual(response.status_code, 200)
                self.assertNotContains(response, "Bob Secret")
                self.assertNotContains(response, "Bob Press")
                self.assertNotContains(response, "Alice Active")
        for params in ({}, {"q": "alice"}, {"exercise": self.bench.pk}):
            with self.subTest(own=params):
                self.assertContains(self.client.get(history, params), "Alice Push")

        before = self.snapshot()
        for label, session in (("other user's", self.bobs), ("active", self.active)):
            edit = reverse("training:history-edit", args=[session.pk])
            data = edit_post("Hacked", self.form_rows(session))
            attempts = {  # name: (method, url, data, headers)
                "detail": (
                    "get",
                    reverse("training:history-detail", args=[session.pk]),
                    {},
                    {},
                ),
                "edit page": ("get", edit, {}, {}),
                "picker": ("get", edit, {"picker": "1"}, HTMX),
                "unsaved action": ("post", edit, data | {"action": "addset:0"}, HTMX),
                "save": ("post", edit, data, {}),
                "delete": (
                    "post",
                    reverse("training:history-delete", args=[session.pk]),
                    {},
                    {},
                ),
            }
            for name, (method, url, params, headers) in attempts.items():
                with self.subTest(f"{label} {name}"):
                    request = getattr(self.client, method)
                    response = request(url, params, headers=headers)
                    self.assertEqual(response.status_code, 404)
                    self.assertEqual(self.snapshot(), before)

        # Your own finished workout: the page opens, and Delete (POST only)
        # removes it with its exercises and sets.
        detail = reverse("training:history-detail", args=[self.mine.pk])
        self.assertContains(self.client.get(detail), "Alice Push")
        delete = reverse("training:history-delete", args=[self.mine.pk])
        self.assertEqual(self.client.get(delete).status_code, 405)
        self.assertRedirects(self.client.post(delete), history)
        self.assertFalse(WorkoutSession.objects.filter(pk=self.mine.pk).exists())
        self.assertFalse(
            SessionSet.objects.filter(session_exercise__session=self.mine).exists()
        )
        self.assertTrue(WorkoutSession.objects.filter(pk=self.bobs.pk).exists())
        self.assertTrue(WorkoutSession.objects.filter(pk=self.active.pk).exists())
