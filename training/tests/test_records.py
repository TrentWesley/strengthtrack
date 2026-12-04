import datetime
from decimal import Decimal
from fractions import Fraction

from django.contrib.auth import get_user_model
from django.test import TestCase

from training.models import Exercise, SessionExercise, SessionSet, WorkoutSession
from training.services import Record, official_records

User = get_user_model()
PASSWORD = "squat-bench-dead-2026"


def at(day):
    return datetime.datetime(2026, 1, day, 18, tzinfo=datetime.UTC)


def jan(day):
    return datetime.date(2026, 1, day)


class OfficialRecordsTests(TestCase):
    def workout(self, user, day, sets, finished=True):
        """``sets`` maps exercise -> [(weight, reps, rpe, checked)]."""
        session = WorkoutSession.objects.create(
            user=user,
            name="Workout",
            started_at=at(day),
            finished_at=at(day) + datetime.timedelta(hours=1) if finished else None,
        )
        order = 0
        for position, (exercise, rows) in enumerate(sets.items(), start=1):
            item = SessionExercise.objects.create(
                session=session, exercise=exercise, position=position
            )
            for n, (weight, reps, rpe, checked) in enumerate(rows, start=1):
                order += checked
                SessionSet.objects.create(
                    session_exercise=item,
                    position=n,
                    weight=Decimal(weight),
                    reps=reps,
                    rpe=None if rpe is None else Decimal(rpe),
                    is_completed=checked,
                    completed_order=order if checked else None,
                )
        return session

    def test_records_follow_prd_rules_and_follow_edits_and_deletions(self):
        alice = User.objects.create_user("alice@example.com", PASSWORD)
        bob = User.objects.create_user("bob@example.com", PASSWORD)
        bench = Exercise.objects.get(name="Barbell Bench Press")
        squat = Exercise.objects.get(name="Back Squat")

        self.workout(
            alice,
            1,
            {
                bench: [
                    ("200", 5, "9", True),  # Est. 1RM 233.33…; RPE is ignored
                    ("225", 1, None, True),  # a single: Est. 1RM is the weight
                    ("185", 12, None, True),  # 12RM; no estimate above 10 reps
                    ("100", 13, None, True),  # no 13RM record (1–12 only)
                ],
                squat: [("405", 1, None, True)],  # another exercise
            },
        )
        jan2 = self.workout(
            alice,
            2,
            {
                bench: [
                    ("240", 5, None, True),  # Est. 1RM exactly 280
                    ("0", 20, None, True),  # weight 0: most reps only
                    ("0", 3, None, True),  # weight 0: no 3RM
                ]
            },
        )
        jan3 = self.workout(
            alice,
            3,
            {
                bench: [
                    ("280", 1, None, True),  # Est. 1RM 280: a tie, date stays Jan 2
                    ("200", 5, None, True),
                    ("300", 5, None, False),  # unchecked: never counts
                ]
            },
        )
        self.workout(bob, 4, {bench: [("500", 1, None, True)]})  # another user
        self.workout(alice, 5, {bench: [("400", 1, None, True)]}, finished=False)

        self.assertEqual(
            official_records(alice, bench),
            {
                "Heaviest": Record(Decimal(280), jan(3)),
                "1RM": Record(Decimal(280), jan(3)),
                "5RM": Record(Decimal(240), jan(2)),
                "12RM": Record(Decimal(185), jan(1)),
                "Most reps": Record(20, jan(2)),
                "Est. 1RM": Record(Fraction(280), jan(2)),
            },
        )

        # Records are computed, never stored: an edited set and a deleted
        # workout are reflected at once.
        SessionSet.objects.filter(
            session_exercise__session=jan3, weight=Decimal(280)
        ).update(weight=Decimal(270))
        jan2.delete()
        self.assertEqual(
            official_records(alice, bench),
            {
                "Heaviest": Record(Decimal(270), jan(3)),
                "1RM": Record(Decimal(270), jan(3)),
                "5RM": Record(Decimal(200), jan(1)),  # Jan 3's 200 × 5 is a tie
                "12RM": Record(Decimal(185), jan(1)),
                "Most reps": Record(13, jan(1)),
                "Est. 1RM": Record(Fraction(270), jan(3)),
            },
        )
        # The estimate is exact, never rounded: 200 × 5 → 200 × 35/30 = 233.33…
        row = Exercise.objects.get(name="Barbell Row")
        self.workout(alice, 6, {row: [("200", 5, None, True)]})
        self.assertEqual(
            official_records(alice, row)["Est. 1RM"], Record(Fraction(700, 3), jan(6))
        )
