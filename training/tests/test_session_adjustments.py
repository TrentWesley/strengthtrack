"""Regular (non-TDD) tests for Phase 5 active-workout adjustments."""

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


class AdjustTestCase(TestCase):
    def setUp(self):
        self.user = User.objects.create_user("lifter@example.com", PASSWORD)
        self.client.force_login(self.user)
        self.bench = Exercise.objects.get(name="Barbell Bench Press")
        self.squat = Exercise.objects.get(name="Back Squat")
        self.row_ = Exercise.objects.get(name="Barbell Row")
        self.template = WorkoutTemplate.objects.create(user=self.user, name="Day")
        for position, exercise in enumerate(
            (self.bench, self.squat, self.row_), start=1
        ):
            TemplateExercise.objects.create(
                template=self.template,
                exercise=exercise,
                position=position,
                set_count=2,
                rep_min=5,
                rep_max=5,
            )
        self.session = start_session(self.user, self.template)

    def item(self, exercise):
        return self.session.items.get(exercise=exercise)

    def url(self, name, *args):
        return reverse(f"training:{name}", args=[self.session.pk, *args])

    def log(self, session_set, weight, reps, check=True):
        save_set_field(session_set, "weight", Decimal(weight))
        save_set_field(session_set, "reps", reps)
        if check:
            toggle_set(session_set)

    def order(self):
        return list(
            self.session.items.order_by("position").values_list("exercise", "position")
        )

    def all_sets(self):
        return list(
            SessionSet.objects.filter(session_exercise__session=self.session)
            .order_by("pk")
            .values_list("pk", "weight", "reps", "is_completed", "completed_order")
        )


class AddSetTests(AdjustTestCase):
    def test_add_set_appends_an_empty_row_and_keeps_values(self):
        bench = self.item(self.bench)
        self.log(bench.sets.first(), 185, 5)
        before = self.all_sets()
        response = self.client.post(self.url("session-set-add", bench.pk), headers=HTMX)
        self.assertContains(response, f'id="card-{bench.pk}"')
        self.assertEqual(
            list(bench.sets.values_list("position", "weight", "is_completed")),
            [(1, Decimal(185), True), (2, None, False), (3, None, False)],
        )
        self.assertEqual(self.all_sets()[:-1], before)


class ReorderTests(AdjustTestCase):
    def test_up_and_down_swap_and_ends_do_not_move(self):
        self.log(self.item(self.bench).sets.first(), 185, 5)
        before = self.all_sets()
        b, s, r = self.bench.pk, self.squat.pk, self.row_.pk

        def move(exercise, direction):
            return self.client.post(
                self.url("session-exercise-move", self.item(exercise).pk),
                {"direction": direction},
                headers=HTMX,
            )

        move(self.squat, "up")
        self.assertEqual(self.order(), [(s, 1), (b, 2), (r, 3)])
        move(self.squat, "down")
        self.assertEqual(self.order(), [(b, 1), (s, 2), (r, 3)])
        move(self.bench, "up")  # first can't move up
        move(self.row_, "down")  # last can't move down
        self.assertEqual(self.order(), [(b, 1), (s, 2), (r, 3)])
        response = move(self.bench, "sideways")
        self.assertEqual(response.status_code, 422)
        self.assertEqual(self.order(), [(b, 1), (s, 2), (r, 3)])
        self.assertEqual(self.all_sets(), before)  # values and check order kept

    def test_first_up_and_last_down_are_disabled(self):
        response = self.client.get(
            reverse("training:session-detail", args=[self.session.pk])
        )
        self.assertContains(
            response, 'aria-label="Move Barbell Bench Press up" disabled'
        )
        self.assertContains(response, 'aria-label="Move Barbell Row down" disabled')
        self.assertNotContains(response, 'aria-label="Move Back Squat up" disabled')


class RemoveExerciseTests(AdjustTestCase):
    def test_remove_exercise_confirms_deletes_its_sets_and_renumbers(self):
        squat = self.item(self.squat)
        self.log(self.item(self.row_).sets.first(), 135, 8)
        url = self.url("session-exercise-remove", squat.pk)

        response = self.client.post(url, headers=HTMX)  # not confirmed
        self.assertContains(response, "Remove Back Squat?")
        self.assertEqual(response["HX-Retarget"], "#dialog-slot")
        self.assertEqual(len(self.order()), 3)

        self.client.post(url, {"confirmed": "1"}, headers=HTMX)
        self.assertEqual(self.order(), [(self.bench.pk, 1), (self.row_.pk, 2)])
        self.assertFalse(
            SessionSet.objects.filter(session_exercise_id=squat.pk).exists()
        )
        row_set = self.item(self.row_).sets.first()
        self.assertEqual((row_set.weight, row_set.completed_order), (Decimal(135), 1))

    def test_removing_every_exercise_leaves_a_valid_empty_workout(self):
        for item in list(self.session.items.all()):
            self.client.post(
                self.url("session-exercise-remove", item.pk),
                {"confirmed": "1"},
                headers=HTMX,
            )
        self.assertEqual(self.order(), [])
        page = self.client.get(
            reverse("training:session-detail", args=[self.session.pk])
        )
        self.assertContains(page, "No exercises yet.")
        self.assertEqual(self.template.items.count(), 3)


class PickerTests(AdjustTestCase):
    def test_search_already_added_and_hidden_exercises(self):
        bob = User.objects.create_user("bob@example.com", PASSWORD)
        Exercise.objects.create(
            owner=self.user,
            name="Pin Bench",
            muscle_group="chest",
            equipment="barbell",
            is_archived=True,
        )
        Exercise.objects.create(
            owner=bob, name="Bob Bench", muscle_group="chest", equipment="barbell"
        )
        response = self.client.get(
            self.url("session-exercise-picker"), {"q": "bench"}, headers=HTMX
        )
        self.assertContains(response, "Incline Barbell Bench Press")
        self.assertNotContains(response, "Back Squat")
        self.assertContains(response, "Already added", count=1)
        self.assertNotContains(response, "Pin Bench")
        self.assertNotContains(response, "Bob Bench")

    def test_malformed_exercise_ids_are_404(self):
        for value in ("abc", "1.5", "-1", "0"):
            with self.subTest(value=value):
                response = self.client.post(
                    self.url("session-exercise-add"), {"exercise": value}, headers=HTMX
                )
                self.assertEqual(response.status_code, 404)
        self.assertEqual(len(self.order()), 3)


class BuildFromScratchTests(TestCase):
    def test_empty_workout_built_up_logged_and_finished(self):
        user = User.objects.create_user("lifter@example.com", PASSWORD)
        self.client.force_login(user)
        self.client.post(reverse("training:session-start-empty"))
        session = WorkoutSession.objects.get(user=user)
        add_url = reverse("training:session-exercise-add", args=[session.pk])
        for name in ("Deadlift", "Pull-Up"):
            self.client.post(
                add_url, {"exercise": Exercise.objects.get(name=name).pk}, headers=HTMX
            )
        deadlift, pullup = session.items.order_by("position")
        self.client.post(
            reverse("training:session-set-add", args=[session.pk, deadlift.pk]),
            headers=HTMX,
        )
        first, second = deadlift.sets.order_by("position")

        def save(session_set, field, value):
            url = reverse("training:set-update", args=[session.pk, session_set.pk])
            return self.client.post(url, {field: value}, headers=HTMX)

        save(first, "weight", "315")
        save(first, "reps", "5")
        self.client.post(
            reverse("training:set-check", args=[session.pk, first.pk]), headers=HTMX
        )
        save(second, "weight", "335")  # entered but never checked
        self.client.post(reverse("training:session-finish", args=[session.pk]))

        session.refresh_from_db()
        self.assertIsNotNone(session.finished_at)
        self.assertEqual(
            list(
                SessionSet.objects.filter(
                    session_exercise__session=session
                ).values_list(
                    "session_exercise__exercise__name", "position", "weight", "reps"
                )
            ),
            [("Deadlift", 1, Decimal(315), 5)],
        )
        self.assertFalse(session.items.filter(pk=pullup.pk).exists())


class EndpointMethodTests(AdjustTestCase):
    def test_adjust_endpoints_require_post(self):
        bench = self.item(self.bench)
        urls = [
            self.url("session-exercise-add"),
            self.url("session-set-add", bench.pk),
            self.url("session-exercise-move", bench.pk),
            self.url("session-exercise-remove", bench.pk),
            self.url("set-remove", bench.sets.first().pk),
        ]
        for url in urls:
            with self.subTest(url=url):
                self.assertEqual(self.client.get(url).status_code, 405)
        self.assertEqual(len(self.order()), 3)


class EditLayoutMarkupTests(AdjustTestCase):
    def test_edit_layout_controls_and_sole_set(self):
        squat = self.item(self.squat)
        self.client.post(
            self.url("set-remove", squat.sets.last().pk), headers=HTMX
        )  # Back Squat now has one set
        response = self.client.get(
            reverse("training:session-detail", args=[self.session.pk])
        )
        self.assertContains(response, ">Edit layout</button>")
        self.assertContains(response, 'class="st-ex-tools"', count=3)
        self.assertContains(response, 'class="st-icon-btn st-remove-set"', count=5)
        self.assertContains(
            response, 'aria-label="Remove set 1" disabled', count=1
        )  # only Back Squat's sole set
        self.assertContains(response, "+ Add set", count=3)
        self.assertContains(response, "+ Add exercise")
