"""Regular (non-TDD) tests for Phase 6 pages: previous column, badges, history."""

import datetime
from decimal import Decimal

from django.contrib.auth import get_user_model
from django.db import connection
from django.test import TestCase
from django.test.utils import CaptureQueriesContext
from django.urls import reverse

from training.models import (
    Exercise,
    SessionExercise,
    SessionSet,
    TemplateExercise,
    WorkoutSession,
    WorkoutTemplate,
)
from training.services import save_set_field, start_session, toggle_set

User = get_user_model()
PASSWORD = "squat-bench-dead-2026"
HTMX = {"HX-Request": "true"}


def at(day):
    return datetime.datetime(2026, 1, day, 18, tzinfo=datetime.UTC)


class RecordsPageTestCase(TestCase):
    def setUp(self):
        self.user = User.objects.create_user("lifter@example.com", PASSWORD)
        self.client.force_login(self.user)
        self.bench = Exercise.objects.get(name="Barbell Bench Press")

    def finished(self, user, day, exercise, sets, name="Push"):
        """A finished workout with checked ``(weight, reps, rpe)`` sets."""
        session = WorkoutSession.objects.create(
            user=user,
            name=name,
            started_at=at(day),
            finished_at=at(day) + datetime.timedelta(hours=1),
        )
        item = SessionExercise.objects.create(
            session=session, exercise=exercise, position=1
        )
        for n, (weight, reps, rpe) in enumerate(sets, start=1):
            SessionSet.objects.create(
                session_exercise=item,
                position=n,
                weight=Decimal(weight),
                reps=reps,
                rpe=None if rpe is None else Decimal(rpe),
                is_completed=True,
                completed_order=n,
            )
        return session

    def active(self, exercises, set_count=2):
        template = WorkoutTemplate.objects.create(user=self.user, name="Today")
        for position, exercise in enumerate(exercises, start=1):
            TemplateExercise.objects.create(
                template=template,
                exercise=exercise,
                position=position,
                set_count=set_count,
                rep_min=5,
                rep_max=5,
            )
        return start_session(self.user, template)

    def page(self, session):
        return self.client.get(reverse("training:session-detail", args=[session.pk]))


class WorkoutPageTests(RecordsPageTestCase):
    def test_previous_column_header_and_badge_text(self):
        self.finished(self.user, 5, self.bench, [("250", 1, "9"), ("200", 5, None)])
        row = Exercise.objects.get(name="Barbell Row")
        session = self.active([self.bench, row])
        first = session.items.get(exercise=self.bench).sets.get(position=1)
        save_set_field(first, "weight", Decimal(235))
        save_set_field(first, "reps", 5)
        toggle_set(first)

        response = self.page(session)
        self.assertContains(response, "Last Jan 5, 2026")
        self.assertContains(response, "250 × 1 @9")  # set 1 matches set 1
        self.assertContains(response, "200 × 5<")  # no RPE, no "@"
        self.assertContains(response, "No previous workout")  # Barbell Row
        # 235 × 5 beats the 5RM (200) and Est. 1RM (250), not the heaviest (250);
        # 5 reps ties most reps (5).
        self.assertContains(response, "New PR · 5RM, Est. 1RM")
        # Previous values are never copied into the inputs.
        second = session.items.get(exercise=self.bench).sets.get(position=2)
        second.refresh_from_db()
        self.assertEqual((second.weight, second.reps), (None, None))

    def test_query_count_does_not_grow_with_exercises(self):
        names = [
            "Barbell Bench Press",
            "Back Squat",
            "Barbell Row",
            "Deadlift",
            "Pull-Up",
            "Overhead Press",
        ]
        exercises = [Exercise.objects.get(name=n) for n in names]
        for exercise in exercises:
            self.finished(self.user, 1, exercise, [("100", 5, None)])

        def count(session):
            with CaptureQueriesContext(connection) as queries:
                self.assertEqual(self.page(session).status_code, 200)
            return len(queries)

        two = self.active(exercises[:2])
        two_count = count(two)
        two.delete()
        self.assertEqual(count(self.active(exercises)), two_count)


class HtmxBadgeUpdateTests(RecordsPageTestCase):
    def test_autosave_and_check_update_badges_out_of_band(self):
        self.finished(self.user, 1, self.bench, [("200", 5, None)])
        session = self.active([self.bench])
        first, second = session.items.get().sets.order_by("position")
        for session_set, weight in ((first, 210), (second, 220)):
            save_set_field(session_set, "weight", Decimal(weight))
            save_set_field(session_set, "reps", 5)
            toggle_set(session_set)

        # Autosave on a checked set: badge lines for the exercise, no inputs.
        url = reverse("training:set-update", args=[session.pk, first.pk])
        response = self.client.post(url, {"weight": "225"}, headers=HTMX)
        self.assertContains(response, "Saved")
        body = response.content.decode()
        self.assertNotIn("<input", body)
        self.assertIn(f'id="set-{first.pk}-pr" hx-swap-oob="true"', body)
        self.assertIn(f'id="set-{second.pk}-pr" hx-swap-oob="true"', body)
        # 225 now comes first, so 220 (set 2) no longer beats anything.
        self.assertIn(f'id="set-{second.pk}-pr" hx-swap-oob="true"></div>', body)

        # Unchecking set 1: its row is re-rendered; set 2's line is updated.
        url = reverse("training:set-check", args=[session.pk, first.pk])
        response = self.client.post(url, headers=HTMX)
        body = response.content.decode()
        self.assertIn(f'id="set-{first.pk}"', body)
        self.assertIn(
            f'id="set-{second.pk}-pr" hx-swap-oob="true">New PR · Heaviest, 5RM',
            body,
        )


class HistoryAndDetailTests(RecordsPageTestCase):
    def test_history_sheet_shows_records_and_last_five_newest_first(self):
        for day in range(1, 8):
            self.finished(
                self.user,
                day,
                self.bench,
                [(str(200 + day), 5, None)],
                name=f"Day {day}",
            )
        url = reverse("training:exercise-history", args=[self.bench.pk])
        response = self.client.get(url, headers=HTMX)
        body = response.content.decode()
        self.assertNotIn("<html", body)
        shown = [f"Day {d}" for d in range(7, 0, -1) if f"Day {d}<" in body]
        self.assertEqual(shown, ["Day 7", "Day 6", "Day 5", "Day 4", "Day 3"])
        self.assertContains(response, "207 lb")
        self.assertEqual(self.client.post(url).status_code, 405)

    def test_detail_page_records_with_dates_estimate_and_dashes(self):
        self.finished(self.user, 5, self.bench, [("225", 5, "8"), ("200", 7, None)])
        response = self.client.get(
            reverse("training:exercise-detail", args=[self.bench.pk])
        )
        self.assertContains(response, "225 lb")
        self.assertContains(response, "262.5 lb")  # 225 × 35/30, shown to 0.1
        self.assertContains(response, "Jan 5, 2026")
        self.assertContains(response, "<span>7RM</span><b>200</b>")
        self.assertContains(response, "<span>12RM</span><b>—</b>")
        self.assertContains(response, "225 × 5 @8")

    def test_estimate_display_rounds_to_one_decimal(self):
        self.finished(self.user, 5, self.bench, [("200", 7, None)])  # 246.66…
        response = self.client.get(
            reverse("training:exercise-detail", args=[self.bench.pk])
        )
        self.assertContains(response, "246.7 lb")

    def test_no_history_shows_dashes(self):
        response = self.client.get(
            reverse("training:exercise-detail", args=[self.bench.pk])
        )
        self.assertContains(response, "No completed workouts yet.")
        self.assertNotContains(response, " lb<")


class PrivacyTests(RecordsPageTestCase):
    def test_other_users_exercises_are_404_and_their_workouts_never_count(self):
        bob = User.objects.create_user("bob@example.com", PASSWORD)
        bobs = Exercise.objects.create(
            owner=bob, name="Bob Press", muscle_group="chest", equipment="barbell"
        )
        for name in ("exercise-history", "exercise-detail"):
            with self.subTest(name):
                url = reverse(f"training:{name}", args=[bobs.pk])
                self.assertEqual(self.client.get(url).status_code, 404)

        self.finished(bob, 9, self.bench, [("405", 3, "9")], name="Bob Day")
        session = self.active([self.bench])
        page = self.page(session)
        self.assertContains(page, "No previous workout")
        self.assertNotContains(page, "405")
        for name in ("exercise-history", "exercise-detail"):
            with self.subTest(own=name):
                response = self.client.get(
                    reverse(f"training:{name}", args=[self.bench.pk])
                )
                self.assertNotContains(response, "405")
                self.assertNotContains(response, "Bob Day")
                self.assertContains(response, "No completed workouts yet.")
