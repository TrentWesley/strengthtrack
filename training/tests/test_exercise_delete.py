from django.contrib.auth import get_user_model
from django.test import TestCase
from django.urls import reverse

from training.models import Exercise, TemplateExercise, WorkoutTemplate

User = get_user_model()
PASSWORD = "squat-bench-dead-2026"


class ExerciseDeleteTests(TestCase):
    # Referenced exercises (archived instead of deleted) are tested in Phases 3 and 4,
    # once templates and workouts exist.

    def test_unreferenced_custom_exercise_is_permanently_deleted(self):
        alice = User.objects.create_user("alice@example.com", PASSWORD)
        exercise = Exercise.objects.create(
            owner=alice, name="Pin Squat", muscle_group="quads", equipment="barbell"
        )
        self.client.force_login(alice)

        response = self.client.post(
            reverse("training:exercise-delete", args=[exercise.pk]), follow=True
        )

        self.assertFalse(Exercise.objects.filter(pk=exercise.pk).exists())
        self.assertRedirects(response, reverse("training:exercises"))
        self.assertContains(response, "Deleted “Pin Squat”.")

    def test_custom_exercise_used_in_a_template_is_archived_not_deleted(self):
        alice = User.objects.create_user("alice@example.com", PASSWORD)
        exercise = Exercise.objects.create(
            owner=alice, name="Pin Press", muscle_group="chest", equipment="barbell"
        )
        template = WorkoutTemplate.objects.create(user=alice, name="Push Day")
        TemplateExercise.objects.create(
            template=template,
            exercise=exercise,
            position=1,
            set_count=3,
            rep_min=5,
            rep_max=5,
        )
        self.client.force_login(alice)

        # The confirmation tells the user it will be archived.
        detail = self.client.get(
            reverse("training:exercise-detail", args=[exercise.pk])
        )
        self.assertContains(
            detail, "used in a template or workout, so it will be archived"
        )

        response = self.client.post(
            reverse("training:exercise-delete", args=[exercise.pk]), follow=True
        )

        exercise.refresh_from_db()
        self.assertTrue(exercise.is_archived)
        self.assertEqual(list(template.exercises.all()), [exercise])
        self.assertContains(response, "Archived “Pin Press”")
        # The Workout tab marks it on the template card.
        workout = self.client.get(reverse("training:workout"))
        self.assertContains(workout, "Pin Press (archived)")
        self.assertContains(
            workout, "Remove or replace archived exercises before starting."
        )
