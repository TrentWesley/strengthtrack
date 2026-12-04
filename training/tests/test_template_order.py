from django.contrib.auth import get_user_model
from django.test import Client, TestCase
from django.urls import reverse

from training.models import Exercise, WorkoutTemplate

from .test_template_validation import editor_data, row

User = get_user_model()
PASSWORD = "squat-bench-dead-2026"


class TemplateOrderTests(TestCase):
    """Users order their own templates on the Workout tab (Move up / Move down)."""

    def setUp(self):
        self.alice = User.objects.create_user("alice@example.com", PASSWORD)
        self.bob = User.objects.create_user("bob@example.com", PASSWORD)
        self.bench = Exercise.objects.get(name="Barbell Bench Press")

    def create(self, client, name):
        response = client.post(
            reverse("training:template-create"), editor_data(name, [row(self.bench)])
        )
        self.assertEqual(response.status_code, 302)
        return WorkoutTemplate.objects.get(name=name)

    def order(self, client):
        response = client.get(reverse("training:workout"))
        return [template.name for template in response.context["templates"]]

    def move(self, client, template, direction):
        url = reverse("training:template-move", args=[template.pk])
        return client.post(url, {"direction": direction})

    def test_each_user_orders_their_own_templates_and_the_order_is_kept(self):
        alice = Client()
        alice.force_login(self.alice)
        bob = Client()
        bob.force_login(self.bob)

        # New templates go to the end, in the order they were created (not A–Z).
        push = self.create(alice, "Push")
        pull = self.create(alice, "Pull")
        legs = self.create(alice, "Legs")
        self.create(bob, "Bob B")
        bobs_a = self.create(bob, "Bob A")
        with self.subTest("new templates go last, in creation order"):
            self.assertEqual(self.order(alice), ["Push", "Pull", "Legs"])
            self.assertEqual(self.order(bob), ["Bob B", "Bob A"])

        with self.subTest("move up and down"):
            self.assertEqual(self.move(alice, legs, "up").status_code, 302)
            self.assertEqual(self.order(alice), ["Push", "Legs", "Pull"])
            self.move(alice, push, "down")
            self.assertEqual(self.order(alice), ["Legs", "Push", "Pull"])

        with self.subTest("the ends and bad input change nothing"):
            self.move(alice, legs, "up")  # already first
            self.move(alice, pull, "down")  # already last
            self.move(alice, push, "sideways")
            self.assertEqual(self.order(alice), ["Legs", "Push", "Pull"])
            self.assertEqual(
                alice.get(
                    reverse("training:template-move", args=[push.pk])
                ).status_code,
                405,
            )

        with self.subTest("the order survives a new login"):
            again = Client()
            self.assertTrue(
                again.login(username="alice@example.com", password=PASSWORD)
            )
            self.assertEqual(self.order(again), ["Legs", "Push", "Pull"])

        with self.subTest("the menu offers only the moves that make sense"):
            page = alice.get(reverse("training:workout")).content.decode()
            self.assertEqual(page.count('value="up">Move up</button>'), 2)
            self.assertEqual(page.count('value="down">Move down</button>'), 2)

        with self.subTest("ordering is private"):
            self.assertEqual(self.move(alice, bobs_a, "up").status_code, 404)
            self.assertEqual(self.order(bob), ["Bob B", "Bob A"])
            self.move(bob, bobs_a, "up")
            self.assertEqual(self.order(bob), ["Bob A", "Bob B"])
            self.assertEqual(self.order(alice), ["Legs", "Push", "Pull"])

        with self.subTest("a new template still goes last"):
            self.create(alice, "Arms")
            self.assertEqual(self.order(alice), ["Legs", "Push", "Pull", "Arms"])
