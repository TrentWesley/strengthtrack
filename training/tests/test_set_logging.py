from decimal import Decimal

from django.contrib.auth import get_user_model
from django.db import IntegrityError, transaction
from django.test import TestCase
from django.urls import reverse

from training.models import Exercise, SessionSet, TemplateExercise, WorkoutTemplate
from training.services import start_session

User = get_user_model()
PASSWORD = "squat-bench-dead-2026"
HTMX = {"HX-Request": "true"}
WEIGHT_ERROR = "Weight must be 0 or more (up to 2 decimals)."
REPS_ERROR = "Reps must be a whole number from 1 to 100."
RPE_ERROR = "RPE must be 1–10 in 0.5 steps."


class SetLoggingTests(TestCase):
    def test_autosave_validates_and_checking_requires_weight_and_reps(self):
        alice = User.objects.create_user("alice@example.com", PASSWORD)
        template = WorkoutTemplate.objects.create(user=alice, name="Push Day")
        TemplateExercise.objects.create(
            template=template,
            exercise=Exercise.objects.get(name="Barbell Bench Press"),
            position=1,
            set_count=2,
            rep_min=5,
            rep_max=5,
        )
        session = start_session(alice, template)
        first, second = SessionSet.objects.filter(
            session_exercise__session=session
        ).order_by("position")
        self.client.force_login(alice)

        def save(session_set, field, value):
            url = reverse("training:set-update", args=[session.pk, session_set.pk])
            return self.client.post(url, {field: value}, headers=HTMX)

        def check(session_set):
            url = reverse("training:set-check", args=[session.pk, session_set.pk])
            return self.client.post(url, headers=HTMX)

        def stored(session_set):
            session_set.refresh_from_db()
            return (session_set.weight, session_set.reps, session_set.rpe)

        # Valid values are saved (weight in pounds, up to 2 decimals).
        for field, value in (("weight", "225.5"), ("reps", "5"), ("rpe", "8.5")):
            with self.subTest(valid=field):
                response = save(first, field, value)
                self.assertEqual(response.status_code, 200)
                self.assertContains(response, "Saved")
        self.assertEqual(stored(first), (Decimal("225.5"), 5, Decimal("8.5")))

        # Invalid values: 422 with an inline error, and the stored value is kept.
        invalid = [
            ("weight", "abc", WEIGHT_ERROR),
            ("weight", "-5", WEIGHT_ERROR),
            ("weight", "1.234", WEIGHT_ERROR),
            ("weight", "10000", WEIGHT_ERROR),
            ("reps", "0", REPS_ERROR),
            ("reps", "101", REPS_ERROR),
            ("reps", "5.5", REPS_ERROR),
            ("rpe", "10.3", RPE_ERROR),
            ("rpe", "11", RPE_ERROR),
            ("rpe", "0.5", RPE_ERROR),
        ]
        valid = {"weight": Decimal("225.5"), "reps": 5, "rpe": Decimal("8.5")}
        for field, value, message in invalid:
            SessionSet.objects.filter(pk=first.pk).update(**valid)  # undo a failed case
            with self.subTest(field=field, value=value):
                response = save(first, field, value)
                self.assertEqual(response.status_code, 422)
                self.assertContains(response, message, status_code=422)
                self.assertEqual(stored(first), (Decimal("225.5"), 5, Decimal("8.5")))

        # Checking needs valid weight and reps; RPE is optional.
        response = check(second)
        self.assertEqual(response.status_code, 422)
        self.assertContains(
            response, "Enter weight and reps before checking this set.", status_code=422
        )
        second.refresh_from_db()
        self.assertFalse(second.is_completed)

        self.assertEqual(check(first).status_code, 200)
        save(second, "weight", "0")
        save(second, "reps", "12")
        response = check(second)
        self.assertContains(response, "done")
        first.refresh_from_db()
        second.refresh_from_db()
        self.assertEqual(
            [(s.is_completed, s.completed_order) for s in (first, second)],
            [(True, 1), (True, 2)],
        )

        # A checked set can never be edited into an invalid state.
        for field in ("weight", "reps"):
            with self.subTest(clear_checked=field):
                response = save(first, field, "")
                self.assertContains(
                    response, "A checked set needs weight and reps.", status_code=422
                )
        self.assertEqual(stored(first), (Decimal("225.5"), 5, Decimal("8.5")))
        self.assertEqual(save(first, "rpe", "").status_code, 200)  # RPE stays optional

        # Unchecking clears the order; checking again takes the next number.
        check(first)
        first.refresh_from_db()
        self.assertEqual((first.is_completed, first.completed_order), (False, None))
        check(first)
        first.refresh_from_db()
        self.assertEqual((first.is_completed, first.completed_order), (True, 3))

        # The database enforces the same rules.
        for bad in (
            {"is_completed": True, "completed_order": 9},  # checked without values
            {"weight": Decimal(-1)},
            {"reps": 0},
            {"reps": 101},
            {"rpe": Decimal(11)},
            {"weight": 1, "reps": 1, "is_completed": True},  # checked without order
        ):
            with (
                self.subTest(database=bad),
                self.assertRaises(IntegrityError),
                transaction.atomic(),
            ):
                SessionSet.objects.create(
                    session_exercise=first.session_exercise, position=9, **bad
                )
