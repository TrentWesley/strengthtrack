"""Regular (non-TDD) tests for Phase 7: history list, detail, delete, edit page."""

import datetime
import re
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
from training.services import (
    add_exercise,
    official_records,
    previous_performance,
    start_empty_session,
)

from .test_history_edit import edit_post

User = get_user_model()
PASSWORD = "squat-bench-dead-2026"
HTMX = {"HX-Request": "true"}


def at(day, hour=18):
    return datetime.datetime(2026, 1, day, hour, tzinfo=datetime.UTC)


class HistoryTestCase(TestCase):
    def setUp(self):
        self.user = User.objects.create_user("lifter@example.com", PASSWORD)
        self.client.force_login(self.user)
        self.bench = Exercise.objects.get(name="Barbell Bench Press")
        self.row = Exercise.objects.get(name="Barbell Row")
        self.squat = Exercise.objects.get(name="Back Squat")

    def finished(self, name, start, plan, minutes=60, user=None):
        """``plan`` maps exercise -> [(weight, reps, rpe)] checked sets."""
        session = WorkoutSession.objects.create(
            user=user or self.user,
            name=name,
            started_at=start,
            finished_at=start + datetime.timedelta(minutes=minutes),
        )
        order = 0
        for position, (exercise, rows) in enumerate(plan.items(), start=1):
            item = SessionExercise.objects.create(
                session=session, exercise=exercise, position=position
            )
            for n, (weight, reps, rpe) in enumerate(rows, start=1):
                order += 1
                SessionSet.objects.create(
                    session_exercise=item,
                    position=n,
                    weight=Decimal(weight),
                    reps=reps,
                    rpe=None if rpe is None else Decimal(rpe),
                    is_completed=True,
                    completed_order=order,
                )
        session.check_counter = order
        session.save()
        return session

    def names(self, response):
        """Workout names on a history page, in order."""
        return re.findall(r'<div class="st-card-title">([^<]*)</div>', response.text)


class HistoryListTests(HistoryTestCase):
    def test_sort_search_and_ties(self):
        self.finished("Push A", at(1), {self.bench: [("100", 5, None)]})
        self.finished("Legs", at(3), {self.squat: [("200", 5, None)]})
        self.finished("push B", at(3), {self.bench: [("100", 5, None)]})  # same start
        url = reverse("training:history")
        self.assertEqual(self.names(self.client.get(url)), ["push B", "Legs", "Push A"])
        oldest = self.client.get(url, {"sort": "oldest"})
        self.assertEqual(self.names(oldest), ["Push A", "Legs", "push B"])
        search = self.client.get(url, {"q": "PUSH"})
        self.assertEqual(self.names(search), ["push B", "Push A"])
        bad = self.client.get(url, {"sort": "sideways", "exercise": "abc"})
        self.assertEqual(self.names(bad), ["push B", "Legs", "Push A"])

    def test_exercise_filter_keeps_whole_workout_counts(self):
        self.finished(
            "Full",
            at(1),
            {
                self.bench: [("100", 5, None), ("100", 5, None)],
                self.row: [("80", 8, None)],
            },
            minutes=65,
        )
        self.finished("Legs", at(2), {self.squat: [("200", 5, None)]}, minutes=45)
        url = reverse("training:history")
        response = self.client.get(url, {"exercise": self.bench.pk})
        self.assertEqual(self.names(response), ["Full"])
        self.assertContains(response, "2 exercises · 3 sets · 1 h 5 min")
        self.assertContains(self.client.get(url), "1 exercise · 1 set · 45 min")

    def test_filter_options_are_exercises_from_your_finished_workouts(self):
        bob = User.objects.create_user("bob@example.com", PASSWORD)
        bobs = Exercise.objects.create(
            owner=bob, name="Bob Press", muscle_group="chest", equipment="barbell"
        )
        self.finished("Mine", at(1), {self.bench: [("100", 5, None)]})
        self.finished("Bob", at(1), {bobs: [("100", 5, None)]}, user=bob)
        active = start_empty_session(self.user)
        add_exercise(active, self.squat)
        response = self.client.get(reverse("training:history"))
        options = re.findall(
            r'<option value="\d+"[^>]*>([^<]*)</option>', response.text
        )
        self.assertEqual(options, ["Barbell Bench Press"])

    def test_twenty_per_page_with_parameters_kept(self):
        for day in range(1, 24):
            self.finished(f"Push {day}", at(day), {self.bench: [("100", 5, None)]})
        url = reverse("training:history")
        params = {"q": "push", "sort": "oldest", "exercise": self.bench.pk}
        first = self.client.get(url, params)
        self.assertEqual(len(self.names(first)), 20)
        self.assertContains(first, "Page 1 of 2")
        next_link = re.search(r'href="(\?[^"]*page=2[^"]*)"', first.text).group(1)
        for part in ("q=push", "sort=oldest", f"exercise={self.bench.pk}"):
            self.assertIn(part, next_link)
        second = self.client.get(url + next_link.replace("&amp;", "&"))
        self.assertEqual(self.names(second), ["Push 21", "Push 22", "Push 23"])

    def test_htmx_returns_only_the_list(self):
        self.finished("Push", at(1), {self.bench: [("100", 5, None)]})
        response = self.client.get(reverse("training:history"), headers=HTMX)
        self.assertNotContains(response, "<html")
        self.assertContains(response, 'id="history-results"')
        self.assertIn("HX-Request", response["Vary"])

    def test_empty_states(self):
        url = reverse("training:history")
        self.assertContains(self.client.get(url), "finished workouts will appear here")
        self.assertContains(self.client.get(url, {"q": "zzz"}), "No workouts match.")

    def test_query_count_does_not_grow_with_workouts(self):
        def count():
            with CaptureQueriesContext(connection) as queries:
                self.client.get(reverse("training:history"))
            return len(queries)

        for day in range(1, 4):
            self.finished(f"W{day}", at(day), {self.bench: [("100", 5, None)]})
        few = count()
        for day in range(4, 20):
            self.finished(f"W{day}", at(day), {self.row: [("100", 5, None)]})
        self.assertEqual(count(), few)


class DetailAndDeleteTests(HistoryTestCase):
    def test_detail_page_shows_sets_edit_and_delete_dialog(self):
        session = self.finished(
            "Push", at(1, 17), {self.bench: [("225", 5, "8"), ("232.5", 3, None)]}
        )
        response = self.client.get(
            reverse("training:history-detail", args=[session.pk])
        )
        self.assertContains(response, "Thu, Jan 1, 2026 · 11:00 AM – 12:00 PM")
        self.assertContains(response, "225 × 5 @8")
        self.assertContains(response, "232.5 × 3<")
        self.assertContains(
            response, reverse("training:history-edit", args=[session.pk])
        )
        self.assertContains(response, "Delete workout?")
        self.assertContains(
            response,
            f'action="{reverse("training:history-delete", args=[session.pk])}"',
        )

    def test_delete_updates_records_and_previous_performance_only(self):
        self.finished("Old", at(1), {self.bench: [("200", 5, None)]})
        best = self.finished("Best", at(2), {self.bench: [("250", 5, None)]})
        template = WorkoutTemplate.objects.create(user=self.user, name="Push")
        TemplateExercise.objects.create(
            template=template,
            exercise=self.bench,
            position=1,
            set_count=3,
            rep_min=5,
            rep_max=5,
        )
        active = start_empty_session(self.user)
        add_exercise(active, self.bench)
        self.assertEqual(
            previous_performance(self.user, active)[self.bench.pk].rows, {1: "250 × 5"}
        )

        response = self.client.post(reverse("training:history-delete", args=[best.pk]))
        self.assertRedirects(response, reverse("training:history"))
        self.assertEqual(
            official_records(self.user, self.bench)["Heaviest"].value, Decimal(200)
        )
        self.assertEqual(
            previous_performance(self.user, active)[self.bench.pk].rows, {1: "200 × 5"}
        )
        self.assertTrue(Exercise.objects.filter(pk=self.bench.pk).exists())
        self.assertEqual(template.items.count(), 1)
        self.assertEqual(active.items.get().sets.count(), 1)


class EditPageTests(HistoryTestCase):
    def setUp(self):
        super().setUp()
        self.session = self.finished(
            "Push",
            at(1),
            {
                self.bench: [("225.5", 5, "8"), ("200", 5, None)],
                self.row: [("80", 8, None)],
            },
        )
        self.url = reverse("training:history-edit", args=[self.session.pk])

    def rows(self):
        return [
            {
                "id": item.pk,
                "exercise": item.exercise_id,
                "sets": [
                    {
                        "id": s.pk,
                        "weight": str(s.weight),
                        "reps": str(s.reps),
                        "done": True,
                    }
                    for s in item.sets.all()
                ],
            }
            for item in self.session.items.order_by("position")
        ]

    def test_edit_page_markup(self):
        response = self.client.get(self.url)
        self.assertContains(response, 'value="Push"')
        self.assertContains(response, 'value="225.5"')  # shown as typed
        self.assertContains(response, 'value="8"')
        self.assertContains(response, 'class="st-save-bar"')
        self.assertNotContains(response, 'data-dirty="1"')  # clean: Cancel just leaves
        self.assertNotContains(response, 'data-changed="1"')
        self.assertContains(response, "Save Changes")
        self.assertContains(response, "Discard changes?")
        self.assertContains(response, "Undo", count=5)  # 2 exercises + 3 sets
        self.assertContains(response, 'inputmode="decimal"')
        self.assertNotContains(response, 'type="number"')
        self.assertNotContains(response, "video", html=False)

    def test_unsaved_actions_keep_typed_values_and_staged_removals(self):
        rows = self.rows()
        rows[0]["sets"][0]["weight"] = "230"  # typed, not saved
        rows[0]["sets"][1]["remove"] = True
        rows[1]["remove"] = True
        data = edit_post("Push", rows)

        response = self.client.post(
            self.url, data | {"action": "addset:0"}, headers=HTMX
        )
        self.assertNotContains(response, "<html")
        body = response.text
        self.assertIn('value="230"', body)
        self.assertIn('data-changed="1"', body)  # Cancel will ask first
        self.assertIn('name="set-1-remove" checked', body)
        self.assertIn('name="ex-1-remove" checked', body)
        self.assertIn('name="set-TOTAL_FORMS" value="4"', body)
        self.assertIn('name="set-2-ex" value="0"', body)  # new set under bench

        squat = self.client.post(
            self.url, data | {"action": f"add:{self.squat.pk}"}, headers=HTMX
        )
        self.assertIn(f'name="ex-2-exercise" value="{self.squat.pk}"', squat.text)
        self.assertIn('name="ex-1-remove" checked', squat.text)

        up = self.client.post(self.url, data | {"action": "up:1"}, headers=HTMX)
        self.assertIn(f'name="ex-0-exercise" value="{self.row.pk}"', up.text)
        self.assertIn('name="ex-0-remove" checked', up.text)  # mark moved with it
        self.assertIn('value="230"', up.text)

        # Crafted actions change nothing and never fail.
        for action in ("add:999999", "addset:9", "up:x", "bogus"):
            with self.subTest(action):
                response = self.client.post(
                    self.url, data | {"action": action}, headers=HTMX
                )
                self.assertEqual(response.status_code, 200)
                self.assertIn('name="ex-TOTAL_FORMS" value="2"', response.text)
                self.assertIn('name="set-TOTAL_FORMS" value="3"', response.text)

        self.session.refresh_from_db()
        self.assertEqual(self.session.items.count(), 2)
        self.assertEqual(
            self.session.items.get(position=1).sets.get(position=1).weight,
            Decimal("225.5"),
        )

    def test_picker_marks_added_and_hides_archived(self):
        Exercise.objects.create(
            owner=self.user,
            name="Archived Press",
            muscle_group="chest",
            equipment="barbell",
            is_archived=True,
        )
        params = {
            "picker": "1",
            "ex-0-exercise": self.bench.pk,
            "ex-1-exercise": self.row.pk,
        }
        response = self.client.get(self.url, params, headers=HTMX)
        self.assertContains(response, "Already added", count=2)
        self.assertContains(response, f'"action": "add:{self.squat.pk}"')
        self.assertNotContains(response, "Archived Press")
        search = self.client.get(self.url, params | {"q": "squat"}, headers=HTMX)
        self.assertContains(search, "Back Squat")
        self.assertNotContains(search, "Barbell Row")

    def test_account_deletion_after_an_edit(self):
        rows = self.rows()
        rows.append(
            {
                "exercise": self.squat.pk,
                "sets": [{"weight": "300", "reps": "5", "done": True}],
            }
        )
        response = self.client.post(self.url, edit_post("Edited", rows))
        self.assertEqual(response.status_code, 302)
        self.client.post(reverse("accounts:delete"), {"password": PASSWORD})
        self.assertFalse(User.objects.filter(pk=self.user.pk).exists())
        self.assertFalse(WorkoutSession.objects.exists())
