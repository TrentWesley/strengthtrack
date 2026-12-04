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
from training.services import save_set_field, start_session, toggle_set

User = get_user_model()
PASSWORD = "squat-bench-dead-2026"
HTMX = {"HX-Request": "true"}


class SetRemovalTests(TestCase):
    def test_remove_set_confirms_recorded_work_keeps_one_set_and_renumbers(self):
        alice = User.objects.create_user("alice@example.com", PASSWORD)
        template = WorkoutTemplate.objects.create(user=alice, name="Push Day")
        TemplateExercise.objects.create(
            template=template,
            exercise=Exercise.objects.get(name="Barbell Bench Press"),
            position=1,
            set_count=4,
            rep_min=5,
            rep_max=5,
        )
        session = start_session(alice, template)
        s1, s2, s3, s4 = SessionSet.objects.filter(
            session_exercise__session=session
        ).order_by("position")
        # s1 checked (order 1); s2 empty; s3 only weight 0; s4 checked (order 2).
        for session_set, values in ((s1, (100, 5)), (s4, (120, 5))):
            save_set_field(session_set, "weight", Decimal(values[0]))
            save_set_field(session_set, "reps", values[1])
            toggle_set(session_set)
        save_set_field(s4, "rpe", Decimal(8))
        save_set_field(s3, "weight", Decimal(0))
        self.client.force_login(alice)

        def remove(session_set, confirmed=False):
            url = reverse("training:set-remove", args=[session.pk, session_set.pk])
            data = {"confirmed": "1"} if confirmed else {}
            return self.client.post(url, data, headers=HTMX)

        def rows():
            return list(
                SessionSet.objects.filter(session_exercise__session=session)
                .order_by("position")
                .values_list(
                    "pk", "position", "weight", "reps", "rpe", "completed_order"
                )
            )

        # An empty, unchecked set is removed at once; the rest renumber 1..n.
        response = remove(s2)
        self.assertEqual(response.status_code, 200)
        self.assertContains(response, f'id="card-{s1.session_exercise_id}"')
        self.assertEqual(
            rows(),
            [
                (s1.pk, 1, Decimal(100), 5, None, 1),
                (s3.pk, 2, Decimal(0), None, None, None),
                (s4.pk, 3, Decimal(120), 5, Decimal(8), 2),
            ],
        )

        # Weight 0 counts as a recorded value, and a checked set is recorded work:
        # without confirmation nothing is deleted and a dialog is returned.
        before = rows()
        for session_set in (s3, s1):
            with self.subTest(unconfirmed=session_set.position):
                response = remove(session_set)
                self.assertContains(response, "Remove set?")
                self.assertEqual(response["HX-Retarget"], "#dialog-slot")
                self.assertEqual(rows(), before)

        # Confirmed: removed; the others keep their values and check order.
        remove(s1, confirmed=True)
        self.assertEqual(
            rows(),
            [
                (s3.pk, 1, Decimal(0), None, None, None),
                (s4.pk, 2, Decimal(120), 5, Decimal(8), 2),
            ],
        )

        # The check counter keeps increasing: the next check gets 3, not a reused 1.
        s3.refresh_from_db()
        save_set_field(s3, "reps", 10)
        toggle_set(s3)
        s3.refresh_from_db()
        self.assertEqual(s3.completed_order, 3)

        # An exercise keeps at least one set, even when confirmed.
        remove(s4, confirmed=True)
        response = remove(s3, confirmed=True)
        self.assertContains(
            response,
            "An exercise keeps at least one set. Remove the exercise instead.",
            status_code=422,
        )
        self.assertEqual(rows(), [(s3.pk, 1, Decimal(0), 10, None, 3)])

        # The template is never changed.
        item = template.items.get()
        self.assertEqual((item.set_count, item.rep_min, item.rep_max), (4, 5, 5))
        self.assertEqual(WorkoutSession.objects.filter(user=alice).count(), 1)
