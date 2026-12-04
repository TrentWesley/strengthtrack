"""Regular (non-TDD) tests for the Phase 2 exercise library."""

from django.contrib.auth import get_user_model
from django.test import TestCase
from django.urls import reverse

from training.models import Exercise

User = get_user_model()
PASSWORD = "squat-bench-dead-2026"
LIBRARY = reverse("training:exercises")


def names(response):
    return [exercise.name for exercise in response.context["page"]]


class LibraryTests(TestCase):
    def setUp(self):
        self.user = User.objects.create_user("lifter@example.com", PASSWORD)
        self.client.force_login(self.user)

    def test_search_matches_part_of_name_ignoring_case(self):
        response = self.client.get(LIBRARY, {"q": "PULL"})
        self.assertEqual(
            names(response),
            ["Cable Pull-Through", "Face Pull", "Lat Pulldown", "Pull-Up"],
        )

    def test_filters_combine_with_each_other_and_search(self):
        response = self.client.get(LIBRARY, {"muscle": "biceps"})
        self.assertEqual(len(names(response)), 7)
        response = self.client.get(
            LIBRARY, {"muscle": "biceps", "equipment": "dumbbell"}
        )
        self.assertEqual(
            names(response), ["Dumbbell Curl", "Hammer Curl", "Incline Dumbbell Curl"]
        )
        response = self.client.get(
            LIBRARY, {"q": "incline", "muscle": "biceps", "equipment": "dumbbell"}
        )
        self.assertEqual(names(response), ["Incline Dumbbell Curl"])

    def test_sort_a_to_z_by_default_and_z_to_a(self):
        params = {"muscle": "calves"}
        a_to_z = [
            "Leg Press Calf Raise",
            "Seated Calf Raise",
            "Single-Leg Dumbbell Calf Raise",
            "Standing Calf Raise",
        ]
        self.assertEqual(names(self.client.get(LIBRARY, params)), a_to_z)
        self.assertEqual(
            names(self.client.get(LIBRARY, {**params, "sort": "za"})), a_to_z[::-1]
        )

    def test_sort_ignores_case(self):
        Exercise.objects.create(
            owner=self.user,
            name="aaa lowercase",
            muscle_group="core",
            equipment="other",
        )
        self.assertEqual(names(self.client.get(LIBRARY))[0], "aaa lowercase")

    def test_pages_of_25_with_parameters_kept(self):
        first = self.client.get(LIBRARY)
        self.assertEqual(len(names(first)), 25)
        self.assertContains(first, "Page 1 of 3")
        last = self.client.get(LIBRARY, {"page": 3})
        self.assertEqual(len(names(last)), 25)
        self.assertEqual(names(last)[-1], "Walking Lunge")

        # Next/Previous links keep search, filter, and sort.
        response = self.client.get(LIBRARY, {"q": "e", "sort": "za", "page": 2})
        self.assertContains(response, "q=e&amp;sort=za&amp;page=1")

    def test_invalid_parameters_fall_back_to_defaults(self):
        response = self.client.get(
            LIBRARY, {"muscle": "neck", "sort": "zz", "page": "x"}
        )
        self.assertEqual(response.status_code, 200)
        self.assertEqual(names(response)[0], "Ab Wheel Rollout")

    def test_htmx_request_gets_only_the_results(self):
        response = self.client.get(
            LIBRARY, {"q": "squat"}, headers={"HX-Request": "true"}
        )
        self.assertContains(response, 'id="exercise-results"')
        self.assertContains(response, "Back Squat")
        self.assertNotContains(response, "<html")
        self.assertIn("HX-Request", response["Vary"])

    def test_htmx_history_restore_gets_the_full_page(self):
        response = self.client.get(
            LIBRARY,
            headers={"HX-Request": "true", "HX-History-Restore-Request": "true"},
        )
        self.assertContains(response, "<html")


class ArchiveAndRestoreTests(TestCase):
    def setUp(self):
        self.user = User.objects.create_user("lifter@example.com", PASSWORD)
        self.client.force_login(self.user)
        self.archived = Exercise.objects.create(
            owner=self.user,
            name="Old Row",
            muscle_group="back",
            equipment="cable",
            is_archived=True,
        )

    def test_archived_hidden_by_default_and_listed_alone_with_toggle(self):
        self.assertNotIn("Old Row", names(self.client.get(LIBRARY, {"q": "row"})))
        self.assertEqual(
            names(self.client.get(LIBRARY, {"archived": "1"})), ["Old Row"]
        )

    def test_restore_makes_exercise_active_again(self):
        response = self.client.post(
            reverse("training:exercise-restore", args=[self.archived.pk])
        )
        self.assertRedirects(
            response, reverse("training:exercise-detail", args=[self.archived.pk])
        )
        self.archived.refresh_from_db()
        self.assertFalse(self.archived.is_archived)
        self.assertIn("Old Row", names(self.client.get(LIBRARY, {"q": "row"})))


class CustomExerciseFormTests(TestCase):
    def setUp(self):
        self.user = User.objects.create_user("lifter@example.com", PASSWORD)
        self.client.force_login(self.user)

    def test_create_saves_private_exercise_and_opens_it(self):
        response = self.client.post(
            reverse("training:exercise-create"),
            {
                "name": "  Paused Bench  ",
                "muscle_group": "chest",
                "equipment": "barbell",
                "description": "2-count pause",
            },
        )
        exercise = Exercise.objects.get(owner=self.user)
        self.assertRedirects(
            response, reverse("training:exercise-detail", args=[exercise.pk])
        )
        self.assertEqual(exercise.name, "Paused Bench")
        self.assertFalse(exercise.is_archived)

    def test_name_muscle_and_equipment_are_required(self):
        response = self.client.post(reverse("training:exercise-create"), {"name": ""})
        form = response.context["form"]
        self.assertEqual(set(form.errors), {"name", "muscle_group", "equipment"})
        self.assertFalse(Exercise.objects.filter(owner=self.user).exists())

    def test_edit_updates_fields(self):
        exercise = Exercise.objects.create(
            owner=self.user, name="Pin Press", muscle_group="chest", equipment="barbell"
        )
        self.client.post(
            reverse("training:exercise-edit", args=[exercise.pk]),
            {
                "name": "Pin Press",
                "muscle_group": "triceps",
                "equipment": "barbell",
                "description": "From pins",
            },
        )
        exercise.refresh_from_db()
        self.assertEqual(
            (exercise.muscle_group, exercise.description), ("triceps", "From pins")
        )

    def test_delete_requires_post(self):
        exercise = Exercise.objects.create(
            owner=self.user, name="Pin Press", muscle_group="chest", equipment="barbell"
        )
        response = self.client.get(
            reverse("training:exercise-delete", args=[exercise.pk])
        )
        self.assertEqual(response.status_code, 405)
        self.assertTrue(Exercise.objects.filter(pk=exercise.pk).exists())


class ExerciseDetailTests(TestCase):
    def setUp(self):
        self.user = User.objects.create_user("lifter@example.com", PASSWORD)
        self.client.force_login(self.user)

    def test_builtin_detail_shows_info_and_no_edit_controls(self):
        builtin = Exercise.objects.get(name="Back Squat")
        response = self.client.get(
            reverse("training:exercise-detail", args=[builtin.pk])
        )
        self.assertContains(response, "Back Squat")
        self.assertContains(response, "Quads · Barbell")
        self.assertContains(response, "Personal records")
        self.assertContains(response, "No completed workouts yet")
        self.assertNotContains(
            response, reverse("training:exercise-edit", args=[builtin.pk])
        )
        self.assertNotContains(response, "Delete exercise")

    def test_custom_detail_has_edit_and_confirmed_delete(self):
        exercise = Exercise.objects.create(
            owner=self.user,
            name="Pin Press",
            muscle_group="chest",
            equipment="barbell",
            description="From pins",
        )
        response = self.client.get(
            reverse("training:exercise-detail", args=[exercise.pk])
        )
        self.assertContains(response, "From pins")
        self.assertContains(
            response, reverse("training:exercise-edit", args=[exercise.pk])
        )
        # Delete opens a confirmation dialog whose form posts to the delete URL.
        self.assertContains(response, 'data-bs-target="#delete-dialog"')
        self.assertContains(
            response,
            f'method="post" action="{reverse("training:exercise-delete", args=[exercise.pk])}"',
        )
