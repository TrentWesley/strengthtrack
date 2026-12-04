import datetime
from decimal import Decimal

from django.contrib.auth import get_user_model
from django.test import TestCase

from training.models import (
    Exercise,
    SessionExercise,
    SessionSet,
    TemplateExercise,
    WorkoutSession,
    WorkoutTemplate,
)
from training.services import (
    add_exercise,
    finish_session,
    move_exercise,
    official_records,
    pr_badges,
    remove_set,
    save_set_field,
    start_empty_session,
    start_session,
    toggle_set,
)

User = get_user_model()
PASSWORD = "squat-bench-dead-2026"
ALL = ["Heaviest", "5RM", "Est. 1RM"]


class PrBadgeTests(TestCase):
    def history(self, user, exercise, sets):
        """A finished workout on Jan 1, 2026 with checked ``(weight, reps)`` sets."""
        start = datetime.datetime(2026, 1, 1, 18, tzinfo=datetime.UTC)
        session = WorkoutSession.objects.create(
            user=user,
            name="Old",
            started_at=start,
            finished_at=start + datetime.timedelta(hours=1),
        )
        item = SessionExercise.objects.create(
            session=session, exercise=exercise, position=1
        )
        for n, (weight, reps) in enumerate(sets, start=1):
            SessionSet.objects.create(
                session_exercise=item,
                position=n,
                weight=Decimal(weight),
                reps=reps,
                is_completed=True,
                completed_order=n,
            )

    def log(self, session_set, weight, reps):
        save_set_field(session_set, "weight", Decimal(weight))
        save_set_field(session_set, "reps", reps)

    def test_badges_follow_check_order_strict_improvement_and_recalculate(self):
        alice = User.objects.create_user("alice@example.com", PASSWORD)
        bob = User.objects.create_user("bob@example.com", PASSWORD)
        bench = Exercise.objects.get(name="Barbell Bench Press")
        squat = Exercise.objects.get(name="Back Squat")
        # Official bench records: 5RM 230, heaviest 230, Est. 1RM 268.33…, most
        # reps 8. Bob's heavier bench must never count for Alice.
        self.history(alice, bench, [("230", 5), ("100", 8)])
        self.history(bob, bench, [("300", 5)])

        template = WorkoutTemplate.objects.create(user=alice, name="Push")
        TemplateExercise.objects.create(
            template=template,
            exercise=bench,
            position=1,
            set_count=4,
            rep_min=5,
            rep_max=5,
        )
        session = start_session(alice, template)
        s1, s2, s3, s4 = SessionSet.objects.filter(
            session_exercise__session=session
        ).order_by("position")

        def badges():
            refreshed = pr_badges(alice, session)
            return {
                n: refreshed.get(s.pk, []) for n, s in enumerate((s1, s2, s3, s4), 1)
            }

        # Check order, not set number: 240 × 5 (set 2) is checked before
        # 235 × 5 (set 1), so only 240 earns the badge.
        self.log(s1, "235", 5)
        self.log(s2, "240", 5)
        toggle_set(s2)
        toggle_set(s1)
        # A tie never earns a badge: set 3 matches 240 × 5.
        self.log(s3, "240", 5)
        toggle_set(s3)
        # Weight 0 can only claim most reps (9 beats 8).
        self.log(s4, "0", 9)
        toggle_set(s4)
        self.assertEqual(badges(), {1: [], 2: ALL, 3: [], 4: ["Most reps"]})

        # Unchecking recalculates: now 235 (set 1) then 240 (set 3) both improve.
        s2.refresh_from_db()
        toggle_set(s2)
        self.assertEqual(badges(), {1: ALL, 2: [], 3: ALL, 4: ["Most reps"]})

        # Editing a checked set recalculates: set 3 at 235 × 5 is now a tie.
        s3.refresh_from_db()
        save_set_field(s3, "weight", Decimal(235))
        self.assertEqual(badges(), {1: ALL, 2: [], 3: [], 4: ["Most reps"]})

        # Removing a set recalculates: without set 1, set 3 sets the records.
        s1.refresh_from_db()
        remove_set(s1, confirmed=True)
        refreshed = pr_badges(alice, session)
        self.assertEqual(refreshed.get(s3.pk), ALL)
        self.assertNotIn(s1.pk, refreshed)

        # The first qualifying set establishes every record it can claim.
        squat_item = add_exercise(session, squat)
        squat_set = squat_item.sets.get()
        self.log(squat_set, "100", 5)
        toggle_set(squat_set)
        first = ["Heaviest", "5RM", "Est. 1RM", "Most reps"]
        self.assertEqual(pr_badges(alice, session)[squat_set.pk], first)

        # Reordering exercises changes nothing.
        move_exercise(squat_item, "up")
        self.assertEqual(pr_badges(alice, session)[squat_set.pk], first)

        # Records become official only when the workout is finished.
        self.assertEqual(official_records(alice, squat), {})
        finish_session(session)
        self.assertEqual(official_records(alice, squat)["5RM"].value, Decimal(100))
        # So the same 100 × 5 in the next workout is a tie: no badge.
        nxt = start_empty_session(alice)
        nxt_set = add_exercise(nxt, squat).sets.get()
        self.log(nxt_set, "100", 5)
        toggle_set(nxt_set)
        self.assertEqual(pr_badges(alice, nxt), {})
