from decimal import Decimal

from django.contrib.auth import get_user_model
from django.test import TestCase
from django.urls import reverse

from training.models import (
    Exercise,
    SessionSet,
    TemplateExercise,
    WorkoutSession,
    WorkoutTemplate,
)
from training.services import start_session

User = get_user_model()
PASSWORD = "squat-bench-dead-2026"


class FinishSessionTests(TestCase):
    def test_finish_needs_a_checked_set_and_keeps_only_checked_sets(self):
        alice = User.objects.create_user("alice@example.com", PASSWORD)
        bench = Exercise.objects.get(name="Barbell Bench Press")
        squat = Exercise.objects.get(name="Back Squat")
        template = WorkoutTemplate.objects.create(user=alice, name="Push Day")
        for position, (exercise, sets) in enumerate(((bench, 3), (squat, 2)), start=1):
            TemplateExercise.objects.create(
                template=template,
                exercise=exercise,
                position=position,
                set_count=sets,
                rep_min=5,
                rep_max=5,
            )
        session = start_session(alice, template)
        self.client.force_login(alice)
        detail_url = reverse("training:session-detail", args=[session.pk])
        finish_url = reverse("training:session-finish", args=[session.pk])

        # The confirmation warns that unchecked sets will be discarded.
        self.assertContains(
            self.client.get(detail_url),
            "Unchecked sets (and any videos on them) will be discarded.",
        )

        # With no checked set, finishing is refused and nothing changes.
        response = self.client.post(finish_url, follow=True)
        self.assertRedirects(response, detail_url)
        self.assertContains(response, "Check at least one set before finishing.")
        session.refresh_from_db()
        self.assertIsNone(session.finished_at)
        self.assertEqual(
            SessionSet.objects.filter(session_exercise__session=session).count(), 5
        )

        # Bench sets 1 and 3 checked; set 2 has values but is unchecked; squat untouched.
        bench_sets = list(
            SessionSet.objects.filter(
                session_exercise__session=session, session_exercise__exercise=bench
            ).order_by("position")
        )
        for n, (weight, done) in enumerate(
            ((225, True), (230, False), (235, True)), start=1
        ):
            bench_set = bench_sets[n - 1]
            bench_set.weight, bench_set.reps = Decimal(weight), 5
            if done:
                bench_set.is_completed, bench_set.completed_order = True, n
            bench_set.save()

        response = self.client.post(finish_url)
        self.assertRedirects(
            response, reverse("training:history-detail", args=[session.pk])
        )
        session.refresh_from_db()
        self.assertIsNotNone(session.finished_at)
        # Unchecked sets are gone, empty exercises are gone, sets are renumbered 1..n.
        self.assertEqual(list(session.exercises.all()), [bench])
        self.assertEqual(
            list(
                SessionSet.objects.filter(session_exercise__session=session)
                .order_by("position")
                .values_list("position", "weight", "is_completed")
            ),
            [(1, Decimal(225), True), (2, Decimal(235), True)],
        )
        history = self.client.get(reverse("training:history-detail", args=[session.pk]))
        self.assertContains(history, "225 × 5")
        self.assertNotContains(history, "230")

        # A new workout can be started afterwards.
        response = self.client.post(reverse("training:session-start-empty"))
        new_session = WorkoutSession.objects.get(user=alice, finished_at__isnull=True)
        self.assertRedirects(
            response, reverse("training:session-detail", args=[new_session.pk])
        )
