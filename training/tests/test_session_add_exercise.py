from decimal import Decimal

from django.contrib.auth import get_user_model
from django.test import TestCase
from django.urls import reverse

from training.models import Exercise, SessionSet, TemplateExercise, WorkoutTemplate
from training.services import save_set_field, start_session

User = get_user_model()
PASSWORD = "squat-bench-dead-2026"
HTMX = {"HX-Request": "true"}


class AddExerciseTests(TestCase):
    def test_add_exercise_accepts_only_allowed_new_exercises(self):
        alice = User.objects.create_user("alice@example.com", PASSWORD)
        bob = User.objects.create_user("bob@example.com", PASSWORD)
        bench = Exercise.objects.get(name="Barbell Bench Press")
        squat = Exercise.objects.get(name="Back Squat")
        spoto = Exercise.objects.create(
            owner=alice, name="Spoto Press", muscle_group="chest", equipment="barbell"
        )
        pin = Exercise.objects.create(
            owner=alice,
            name="Pin Press",
            muscle_group="chest",
            equipment="barbell",
            is_archived=True,
        )
        bobs = Exercise.objects.create(
            owner=bob, name="Bob Press", muscle_group="chest", equipment="barbell"
        )
        template = WorkoutTemplate.objects.create(user=alice, name="Push Day")
        TemplateExercise.objects.create(
            template=template,
            exercise=bench,
            position=1,
            set_count=2,
            rep_min=5,
            rep_max=5,
        )
        session = start_session(alice, template)
        first = SessionSet.objects.filter(session_exercise__session=session).first()
        save_set_field(first, "weight", Decimal(185))
        self.client.force_login(alice)
        url = reverse("training:session-exercise-add", args=[session.pk])

        def add(exercise_id):
            return self.client.post(url, {"exercise": exercise_id}, headers=HTMX)

        def layout():
            return [
                (
                    item.exercise,
                    item.position,
                    item.rep_min,
                    list(item.sets.values_list("position", "weight", "is_completed")),
                )
                for item in session.items.order_by("position")
            ]

        # A built-in and your own active custom exercise are added at the end,
        # each with one empty set and no targets; saved values are kept.
        for exercise in (squat, spoto):
            with self.subTest(add=exercise.name):
                response = add(exercise.pk)
                self.assertEqual(response.status_code, 200)
                self.assertContains(response, exercise.name)
        self.assertEqual(
            layout(),
            [
                (bench, 1, 5, [(1, Decimal(185), False), (2, None, False)]),
                (squat, 2, None, [(1, None, False)]),
                (spoto, 3, None, [(1, None, False)]),
            ],
        )

        # A duplicate is refused with a message; nothing changes.
        before = layout()
        response = add(bench.pk)
        self.assertContains(
            response, "Barbell Bench Press is already in this workout.", status_code=422
        )
        self.assertEqual(layout(), before)

        # Archived, another user's, or unknown exercises can't be added, even with
        # a crafted request.
        for exercise_id in (pin.pk, bobs.pk, 999999, ""):
            with self.subTest(refused=exercise_id):
                self.assertEqual(add(exercise_id).status_code, 404)
                self.assertEqual(layout(), before)

        # The template is never changed.
        self.assertEqual(
            list(template.items.values_list("exercise", "set_count")), [(bench.pk, 2)]
        )
