from django.contrib.auth import get_user_model
from django.test import TestCase
from django.urls import reverse

from training.models import Exercise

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
