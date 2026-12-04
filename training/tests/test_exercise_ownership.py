from django.contrib.auth import get_user_model
from django.test import TestCase
from django.urls import reverse

from training.models import Exercise

User = get_user_model()
PASSWORD = "squat-bench-dead-2026"
FIELDS = {"muscle_group": "back", "equipment": "cable", "description": ""}


class ExerciseOwnershipTests(TestCase):
    def test_custom_exercises_are_private_and_builtins_are_read_only(self):
        alice = User.objects.create_user("alice@example.com", PASSWORD)
        bob = User.objects.create_user("bob@example.com", PASSWORD)
        secret = Exercise.objects.create(owner=alice, name="Alice Secret Row", **FIELDS)
        archived = Exercise.objects.create(
            owner=alice, name="Alice Old Row", is_archived=True, **FIELDS
        )
        builtin = Exercise.objects.get(name="Deadlift")
        self.client.force_login(bob)

        # Bob gets 404 for every page and action on Alice's exercises.
        for name, method, exercise in [
            ("exercise-detail", "get", secret),
            ("exercise-edit", "get", secret),
            ("exercise-edit", "post", secret),
            ("exercise-delete", "post", secret),
            ("exercise-restore", "post", archived),
        ]:
            with self.subTest(view=name, method=method):
                url = reverse(f"training:{name}", args=[exercise.pk])
                data = {**FIELDS, "name": "Stolen"} if name == "exercise-edit" else {}
                response = getattr(self.client, method)(url, data)
                self.assertEqual(response.status_code, 404)

        # Nothing of Alice's changed.
        secret.refresh_from_db()
        archived.refresh_from_db()
        self.assertEqual((secret.name, secret.owner), ("Alice Secret Row", alice))
        self.assertTrue(archived.is_archived)

        # Built-ins can be viewed but not edited, deleted, or restored.
        self.assertEqual(
            self.client.get(
                reverse("training:exercise-detail", args=[builtin.pk])
            ).status_code,
            200,
        )
        for name, method in [
            ("exercise-edit", "get"),
            ("exercise-edit", "post"),
            ("exercise-delete", "post"),
            ("exercise-restore", "post"),
        ]:
            with self.subTest(builtin=name, method=method):
                url = reverse(f"training:{name}", args=[builtin.pk])
                response = getattr(self.client, method)(
                    url, {**FIELDS, "name": "Changed"}
                )
                self.assertEqual(response.status_code, 404)
        builtin.refresh_from_db()
        self.assertEqual((builtin.name, builtin.owner), ("Deadlift", None))

        # Bob's library never lists Alice's exercises, archived or not.
        for params in ({"q": "Alice"}, {"q": "Alice", "archived": "1"}):
            with self.subTest(library=params):
                response = self.client.get(reverse("training:exercises"), params)
                self.assertEqual(list(response.context["page"]), [])
