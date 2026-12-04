from decimal import Decimal

from django.contrib.auth import get_user_model
from django.db import IntegrityError, transaction
from django.test import TestCase
from django.urls import reverse
from django.utils import timezone

from training.models import Exercise, TemplateExercise, WorkoutSession, WorkoutTemplate

User = get_user_model()
PASSWORD = "squat-bench-dead-2026"


class StartSessionTests(TestCase):
    def test_start_copies_template_into_independent_session_with_rules(self):
        alice = User.objects.create_user("alice@example.com", PASSWORD)
        bench = Exercise.objects.get(name="Barbell Bench Press")
        squat = Exercise.objects.get(name="Back Squat")
        template = WorkoutTemplate.objects.create(user=alice, name="Push Day")
        TemplateExercise.objects.create(
            template=template,
            exercise=bench,
            position=1,
            set_count=3,
            rep_min=5,
            rep_max=5,
            rpe_min=Decimal("7.5"),
            rpe_max=Decimal("8.5"),
        )
        TemplateExercise.objects.create(
            template=template,
            exercise=squat,
            position=2,
            set_count=2,
            rep_min=8,
            rep_max=12,
        )
        self.client.force_login(alice)
        start_url = reverse("training:session-start", args=[template.pk])

        # Starting copies the exercises, order, and targets, with empty planned sets.
        response = self.client.post(start_url)
        session = WorkoutSession.objects.get(user=alice)
        self.assertRedirects(
            response, reverse("training:session-detail", args=[session.pk])
        )
        self.assertEqual((session.name, session.finished_at), ("Push Day", None))
        self.assertEqual(
            list(session.exercises.order_by("session_items__position")), [bench, squat]
        )
        items = list(session.items.order_by("position"))
        self.assertEqual(
            [
                (i.exercise, i.position, i.rep_min, i.rep_max, i.rpe_min, i.rpe_max)
                for i in items
            ],
            [
                (bench, 1, 5, 5, Decimal("7.5"), Decimal("8.5")),
                (squat, 2, 8, 12, None, None),
            ],
        )
        for item, count in zip(items, (3, 2), strict=True):
            self.assertEqual(
                list(
                    item.sets.values_list(
                        "position", "weight", "reps", "rpe", "is_completed"
                    )
                ),
                [(n, None, None, None, False) for n in range(1, count + 1)],
            )

        # The template is untouched, and later template edits don't change the session.
        self.assertEqual(
            list(template.exercises.order_by("template_items__position")),
            [bench, squat],
        )
        template.items.filter(exercise=bench).update(rep_min=10, rep_max=10)
        template.items.filter(exercise=squat).delete()
        self.assertEqual(
            [
                (i.exercise, i.rep_min, i.sets.count())
                for i in session.items.order_by("position")
            ],
            [(bench, 5, 3), (squat, 8, 2)],
        )

        # Only one active workout: the service refuses a second start...
        response = self.client.post(start_url, follow=True)
        self.assertEqual(WorkoutSession.objects.filter(user=alice).count(), 1)
        self.assertContains(response, "Finish or discard your current workout first.")
        # ...and so does the database.
        with self.assertRaises(IntegrityError), transaction.atomic():
            WorkoutSession.objects.create(user=alice, name="Sneaky")

        # A template with an archived exercise can't be started; the message names it.
        session.finished_at = timezone.now()
        session.save()
        pin = Exercise.objects.create(
            owner=alice, name="Pin Press", muscle_group="chest", equipment="barbell"
        )
        pin_day = WorkoutTemplate.objects.create(user=alice, name="Pin Day")
        TemplateExercise.objects.create(
            template=pin_day,
            exercise=pin,
            position=1,
            set_count=3,
            rep_min=3,
            rep_max=3,
        )
        pin.is_archived = True
        pin.save()
        response = self.client.post(
            reverse("training:session-start", args=[pin_day.pk]), follow=True
        )
        self.assertEqual(WorkoutSession.objects.filter(user=alice).count(), 1)
        self.assertContains(
            response, "Remove or replace Pin Press in this template before starting."
        )

    def test_empty_workout_follows_the_one_active_rule(self):
        alice = User.objects.create_user("alice@example.com", PASSWORD)
        self.client.force_login(alice)
        url = reverse("training:session-start-empty")
        response = self.client.post(url)
        session = WorkoutSession.objects.get(user=alice)
        self.assertRedirects(
            response, reverse("training:session-detail", args=[session.pk])
        )
        self.assertEqual((session.name, session.items.count()), ("Workout", 0))
        response = self.client.post(url, follow=True)
        self.assertEqual(WorkoutSession.objects.filter(user=alice).count(), 1)
        self.assertContains(response, "Finish or discard your current workout first.")
