import datetime
from decimal import Decimal

from django.contrib.auth import get_user_model
from django.test import TestCase

from training.models import Exercise, SessionExercise, SessionSet, WorkoutSession
from training.services import Previous, previous_performance

User = get_user_model()
PASSWORD = "squat-bench-dead-2026"


def at(day, hour=18):
    """A fixed time on day ``day`` of January 2026 (UTC; noon or later in Chicago)."""
    return datetime.datetime(2026, 1, day, hour, tzinfo=datetime.UTC)


class PreviousPerformanceTests(TestCase):
    def workout(self, user, started, sets, finished=True, name="Workout"):
        """A workout; ``sets`` maps exercise -> [(weight, reps, rpe, checked)]."""
        session = WorkoutSession.objects.create(
            user=user,
            name=name,
            started_at=started,
            finished_at=started + datetime.timedelta(hours=1) if finished else None,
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
                    weight=None if weight is None else Decimal(weight),
                    reps=reps,
                    rpe=None if rpe is None else Decimal(rpe),
                    is_completed=checked,
                    completed_order=order if checked else None,
                )
        return session

    def test_previous_picks_latest_qualifying_workout_and_matches_by_set(self):
        alice = User.objects.create_user("alice@example.com", PASSWORD)
        bob = User.objects.create_user("bob@example.com", PASSWORD)
        bench = Exercise.objects.get(name="Barbell Bench Press")
        squat = Exercise.objects.get(name="Back Squat")
        pullup = Exercise.objects.get(name="Pull-Up")
        row = Exercise.objects.get(name="Barbell Row")

        # Jan 1 ("Push" template): bench and pull-ups (bodyweight, weight 0).
        self.workout(
            alice,
            at(1),
            {bench: [("200", 5, "8", True)], pullup: [("0", 12, None, True)]},
            name="Push",
        )
        # Jan 3, two workouts with the same start time: the later-created one wins.
        self.workout(alice, at(3), {squat: [("300", 5, None, True)]})
        self.workout(alice, at(3), {squat: [("305", 5, None, True)]})
        # Jan 5 ("Upper", a different template): bench sets 1-2 checked, set 3
        # unchecked; pull-ups only unchecked, so Jan 5 doesn't count for them.
        self.workout(
            alice,
            at(5),
            {
                bench: [
                    ("225", 5, "8", True),
                    ("232.5", 3, None, True),
                    ("235", 2, None, False),
                ],
                pullup: [("0", 15, None, False)],
            },
            name="Upper",
        )
        # Jan 7: bench present but nothing checked, so it doesn't qualify.
        self.workout(alice, at(7), {bench: [("250", 5, None, False)]})
        # Jan 10: Bob's newer bench workout is never used for Alice.
        self.workout(bob, at(10), {bench: [("400", 1, None, True)]})
        # Jan 12: Alice's current (unfinished) workout, already with a checked set.
        current = self.workout(
            alice,
            at(12),
            {
                bench: [("260", 5, None, True)],
                pullup: [(None, None, None, False)],
                squat: [(None, None, None, False)],
                row: [(None, None, None, False)],
            },
            finished=False,
        )

        self.assertEqual(
            previous_performance(alice, current),
            {
                bench.pk: Previous(
                    datetime.date(2026, 1, 5), {1: "225 × 5 @8", 2: "232.5 × 3"}
                ),
                pullup.pk: Previous(datetime.date(2026, 1, 1), {1: "0 × 12"}),
                squat.pk: Previous(datetime.date(2026, 1, 3), {1: "305 × 5"}),
                # Barbell Row has never been done: no entry, so "No previous workout".
            },
        )
