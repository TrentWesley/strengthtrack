from django.contrib.auth import get_user_model
from django.db import IntegrityError, transaction
from django.test import TestCase
from django.urls import reverse

from training.models import Exercise

User = get_user_model()
PASSWORD = "squat-bench-dead-2026"
FIELDS = {"muscle_group": "quads", "equipment": "barbell", "description": ""}


class ExerciseNameUniquenessTests(TestCase):
    def test_names_unique_ignoring_case_among_builtins_and_own_but_not_across_users(
        self,
    ):
        alice = User.objects.create_user("alice@example.com", PASSWORD)
        bob = User.objects.create_user("bob@example.com", PASSWORD)
        create_url = reverse("training:exercise-create")
        self.client.force_login(alice)

        # A custom name may not clash with a built-in, whatever the case.
        response = self.client.post(
            create_url, {**FIELDS, "name": "barbell BENCH press"}
        )
        self.assertFalse(Exercise.objects.filter(owner=alice).exists())
        self.assertFormError(
            response.context["form"],
            "name",
            "An exercise named “Barbell Bench Press” already exists.",
        )

        # Nor with the user's own exercises, whatever the case.
        self.client.post(create_url, {**FIELDS, "name": "Paused Squat"})
        response = self.client.post(create_url, {**FIELDS, "name": "PAUSED squat"})
        self.assertEqual(Exercise.objects.filter(owner=alice).count(), 1)
        self.assertFormError(
            response.context["form"],
            "name",
            "An exercise named “Paused Squat” already exists.",
        )

        # Editing an exercise may keep its own name (here, with new capitalization).
        paused = Exercise.objects.get(owner=alice)
        self.client.post(
            reverse("training:exercise-edit", args=[paused.pk]),
            {**FIELDS, "name": "Paused squat"},
        )
        paused.refresh_from_db()
        self.assertEqual(paused.name, "Paused squat")

        # Another user may use the same name: custom exercises are private.
        self.client.force_login(bob)
        self.client.post(create_url, {**FIELDS, "name": "PAUSED SQUAT"})
        self.assertTrue(
            Exercise.objects.filter(owner=bob, name="PAUSED SQUAT").exists()
        )

        # The database enforces it too, even when forms are bypassed.
        for duplicate in (
            Exercise(owner=alice, name="paused SQUAT", **FIELDS),
            Exercise(owner=None, name="DEADLIFT", **FIELDS),
        ):
            with (
                self.subTest(duplicate=duplicate.name),
                self.assertRaises(IntegrityError),
                transaction.atomic(),
            ):
                Exercise.objects.bulk_create([duplicate])

    def test_archived_exercises_still_reserve_their_names(self):
        alice = User.objects.create_user("alice@example.com", PASSWORD)
        Exercise.objects.create(
            owner=alice, name="Pin Press", is_archived=True, **FIELDS
        )
        self.client.force_login(alice)
        response = self.client.post(
            reverse("training:exercise-create"), {**FIELDS, "name": "pin press"}
        )
        self.assertFormError(
            response.context["form"],
            "name",
            "An exercise named “Pin Press” already exists.",
        )
        self.assertEqual(Exercise.objects.filter(owner=alice).count(), 1)


class BuiltinExerciseTests(TestCase):
    def test_exactly_75_unique_builtins_cover_every_muscle_and_equipment(self):
        builtins = Exercise.objects.filter(owner__isnull=True)
        names = [name.lower() for name in builtins.values_list("name", flat=True)]
        self.assertEqual(len(names), 75)
        self.assertEqual(len(set(names)), 75)
        self.assertFalse(builtins.filter(is_archived=True).exists())
        self.assertEqual(
            set(builtins.values_list("muscle_group", flat=True)),
            set(Exercise.MuscleGroup.values),
        )
        self.assertEqual(
            set(builtins.values_list("equipment", flat=True)),
            set(Exercise.Equipment.values),
        )
