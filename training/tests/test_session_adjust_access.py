from django.contrib.auth import get_user_model
from django.db import transaction
from django.test import TestCase
from django.urls import reverse
from django.utils import timezone

from training.models import (
    Exercise,
    SessionExercise,
    SessionSet,
    TemplateExercise,
    WorkoutTemplate,
)
from training.services import start_session

User = get_user_model()
PASSWORD = "squat-bench-dead-2026"
HTMX = {"HX-Request": "true"}


class AdjustAccessTests(TestCase):
    def test_adjust_endpoints_are_404_for_other_users_and_finished_workouts(self):
        alice = User.objects.create_user("alice@example.com", PASSWORD)
        bob = User.objects.create_user("bob@example.com", PASSWORD)
        bench = Exercise.objects.get(name="Barbell Bench Press")
        squat = Exercise.objects.get(name="Back Squat")

        def workout(user, finished=False):
            template = WorkoutTemplate.objects.create(user=user, name="Day")
            for position, exercise in enumerate((bench, squat), start=1):
                TemplateExercise.objects.create(
                    template=template,
                    exercise=exercise,
                    position=position,
                    set_count=2,
                    rep_min=5,
                    rep_max=5,
                )
            session = start_session(user, template)
            if finished:
                session.finished_at = timezone.now()
                session.save()
            return session

        alice_done = workout(alice, finished=True)
        alice_active = workout(alice)
        bob_active = workout(bob)

        def snapshot():
            return (
                list(SessionExercise.objects.values_list("pk", "session", "position")),
                list(
                    SessionSet.objects.values_list("pk", "session_exercise", "position")
                ),
            )

        def requests(session, item_session=None):
            """Every Phase 5 endpoint aimed at ``session`` (items/sets taken from
            ``item_session``, to also try mixing ids across workouts)."""
            source = item_session or session
            item = source.items.order_by("position").first()
            a_set = item.sets.order_by("position").last()
            s = session.pk
            return [
                ("get", reverse("training:session-exercise-picker", args=[s]), {}),
                (
                    "post",
                    reverse("training:session-exercise-add", args=[s]),
                    {"exercise": Exercise.objects.get(name="Deadlift").pk},
                ),
                ("post", reverse("training:session-set-add", args=[s, item.pk]), {}),
                (
                    "post",
                    reverse("training:session-exercise-move", args=[s, item.pk]),
                    {"direction": "down"},
                ),
                (
                    "post",
                    reverse("training:session-exercise-remove", args=[s, item.pk]),
                    {"confirmed": "1"},
                ),
                (
                    "post",
                    reverse("training:set-remove", args=[s, a_set.pk]),
                    {"confirmed": "1"},
                ),
            ]

        cases = {
            # Bob aims at Alice's active workout.
            "other user's workout": (bob, requests(alice_active)),
            # Bob uses his own workout id with Alice's exercise and set ids (only
            # the endpoints that take those ids; the first two take none).
            "own id, other user's rows": (
                bob,
                requests(bob_active, alice_active)[2:],
            ),
            # Alice aims at her own finished workout.
            "own finished workout": (alice, requests(alice_done)),
        }
        before = snapshot()
        for label, (user, attempts) in cases.items():
            self.client.force_login(user)
            for method, url, data in attempts:
                # Each attempt is rolled back, so one wrong change can't
                # cascade into the next attempt.
                savepoint = transaction.savepoint()
                with self.subTest(label, url=url):
                    response = getattr(self.client, method)(url, data, headers=HTMX)
                    self.assertEqual(response.status_code, 404)
                    self.assertEqual(snapshot(), before)
                transaction.savepoint_rollback(savepoint)
