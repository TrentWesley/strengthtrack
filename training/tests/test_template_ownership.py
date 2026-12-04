from django.contrib.auth import get_user_model
from django.test import TestCase
from django.urls import reverse

from training.models import Exercise, TemplateExercise, WorkoutTemplate
from training.tests.test_template_validation import editor_data, row

User = get_user_model()
PASSWORD = "squat-bench-dead-2026"
HTMX = {"HX-Request": "true"}


class TemplateOwnershipTests(TestCase):
    def test_templates_private_and_only_visible_active_exercises_can_be_added(self):
        alice = User.objects.create_user("alice@example.com", PASSWORD)
        bob = User.objects.create_user("bob@example.com", PASSWORD)
        alice_row = Exercise.objects.create(
            owner=alice, name="Alice Secret Row", muscle_group="back", equipment="cable"
        )
        bob_old = Exercise.objects.create(
            owner=bob,
            name="Bob Old Press",
            muscle_group="chest",
            equipment="machine",
            is_archived=True,
        )
        bench = Exercise.objects.get(name="Barbell Bench Press")
        alice_template = WorkoutTemplate.objects.create(user=alice, name="Alice Pull")
        TemplateExercise.objects.create(
            template=alice_template,
            exercise=alice_row,
            position=1,
            set_count=3,
            rep_min=8,
            rep_max=10,
        )
        self.client.force_login(bob)

        # 1. Every page and htmx endpoint for Alice's template is 404 for Bob.
        edit_url = reverse("training:template-edit", args=[alice_template.pk])
        save = editor_data("Stolen", [row(bench)])
        requests = [
            ("edit page", "get", edit_url, {}),
            ("picker", "get", edit_url, {"picker": "1"}),
            ("save", "post", edit_url, save),
            ("add action", "post", edit_url, {**save, "action": f"add:{bench.pk}"}),
            ("remove action", "post", edit_url, {**save, "action": "remove:0"}),
            (
                "delete",
                "post",
                reverse("training:template-delete", args=[alice_template.pk]),
                {},
            ),
        ]
        for label, method, url, data in requests:
            with self.subTest(label):
                response = getattr(self.client, method)(url, data, headers=HTMX)
                self.assertEqual(response.status_code, 404)
        self.assertTrue(WorkoutTemplate.objects.filter(pk=alice_template.pk).exists())
        alice_template.refresh_from_db()
        self.assertEqual(alice_template.name, "Alice Pull")
        self.assertEqual(list(alice_template.exercises.all()), [alice_row])
        self.assertNotContains(
            self.client.get(reverse("training:workout")), "Alice Pull"
        )

        # 2. The picker never offers Alice's custom exercise or Bob's archived one.
        create_url = reverse("training:template-create")
        for q in ("Alice", "Bob Old"):
            with self.subTest(picker=q):
                response = self.client.get(
                    create_url, {"picker": "1", "q": q}, headers=HTMX
                )
                self.assertContains(response, "No exercises match.")

        # 3. Crafted requests can't add them either: not as an editor action...
        for exercise in (alice_row, bob_old):
            with self.subTest(add_action=exercise.name):
                data = {**editor_data("Push", []), "action": f"add:{exercise.pk}"}
                response = self.client.post(create_url, data, headers=HTMX)
                self.assertNotContains(response, exercise.name)
        # ...and not in a saved row.
        for exercise in (alice_row, bob_old):
            with self.subTest(save=exercise.name):
                self.client.post(create_url, editor_data("Push", [row(exercise)]))
                self.assertFalse(WorkoutTemplate.objects.filter(user=bob).exists())

        # 4. A template that already contains an exercise that was archived later
        #    stays editable: it can be saved with that exercise still in it.
        bob_dip = Exercise.objects.create(
            owner=bob, name="Bob Dip", muscle_group="triceps", equipment="bodyweight"
        )
        self.client.post(create_url, editor_data("Arms", [row(bob_dip)]))
        arms = WorkoutTemplate.objects.get(user=bob, name="Arms")
        bob_dip.is_archived = True
        bob_dip.save()
        response = self.client.post(
            reverse("training:template-edit", args=[arms.pk]),
            editor_data("Arms Day", [row(bob_dip, sets="4")]),
        )
        self.assertRedirects(response, reverse("training:workout"))
        arms.refresh_from_db()
        self.assertEqual((arms.name, arms.items.get().set_count), ("Arms Day", 4))
