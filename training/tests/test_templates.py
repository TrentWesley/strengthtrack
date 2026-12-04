"""Regular (non-TDD) tests for Phase 3 workout templates."""

from decimal import Decimal

from django.contrib.auth import get_user_model
from django.test import TestCase
from django.urls import reverse

from training.models import Exercise, TemplateExercise, WorkoutTemplate
from training.tests.test_template_validation import editor_data, row

User = get_user_model()
PASSWORD = "squat-bench-dead-2026"
HTMX = {"HX-Request": "true"}


class TemplateTestCase(TestCase):
    def setUp(self):
        self.user = User.objects.create_user("lifter@example.com", PASSWORD)
        self.client.force_login(self.user)
        self.bench = Exercise.objects.get(name="Barbell Bench Press")
        self.squat = Exercise.objects.get(name="Back Squat")
        self.row_ = Exercise.objects.get(name="Barbell Row")

    def make_template(self, name, exercises, user=None):
        template = WorkoutTemplate.objects.create(user=user or self.user, name=name)
        for position, exercise in enumerate(exercises, start=1):
            TemplateExercise.objects.create(
                template=template,
                exercise=exercise,
                position=position,
                set_count=3,
                rep_min=8,
                rep_max=10,
            )
        return template


class EditorActionTests(TemplateTestCase):
    """Add/up/down/remove re-render the rows from what was typed, without saving."""

    def act(self, url, rows, action, name="Push Day"):
        data = {**editor_data(name, rows), "action": action}
        return self.client.post(url, data, headers=HTMX)

    def test_add_keeps_typed_values_and_saves_nothing(self):
        url = reverse("training:template-create")
        response = self.act(
            url, [row(self.bench, sets="4", reps=("6", "8"))], f"add:{self.squat.pk}"
        )
        self.assertContains(response, 'id="template-rows"')
        self.assertNotContains(response, "<html")
        self.assertContains(response, 'value="4"')
        self.assertContains(response, 'value="6"')
        self.assertContains(response, "Back Squat")
        self.assertFalse(WorkoutTemplate.objects.exists())

    def test_adding_an_exercise_twice_is_ignored(self):
        url = reverse("training:template-create")
        response = self.act(url, [row(self.bench)], f"add:{self.bench.pk}")
        self.assertContains(response, 'name="rows-TOTAL_FORMS" value="1"', html=False)

    def test_move_and_remove_keep_values_and_order(self):
        url = reverse("training:template-create")
        rows = [
            row(self.bench, sets="1"),
            row(self.squat, sets="2"),
            row(self.row_, sets="3"),
        ]

        def order(response):
            names = ["Barbell Bench Press", "Back Squat", "Barbell Row"]
            text = response.content.decode()
            return sorted((n for n in names if n in text), key=text.index)

        self.assertEqual(
            order(self.act(url, rows, "up:1")),
            ["Back Squat", "Barbell Bench Press", "Barbell Row"],
        )
        self.assertEqual(
            order(self.act(url, rows, "down:1")),
            ["Barbell Bench Press", "Barbell Row", "Back Squat"],
        )
        response = self.act(url, rows, "remove:0")
        self.assertEqual(order(response), ["Back Squat", "Barbell Row"])
        self.assertContains(response, 'value="2"')
        # The first row can't move up and the last can't move down.
        response = self.act(url, rows, "up:0")
        self.assertEqual(
            order(response), ["Barbell Bench Press", "Back Squat", "Barbell Row"]
        )
        self.assertEqual(response.content.decode().count(" disabled>"), 2)

    def test_actions_on_existing_template_change_nothing_until_save(self):
        template = self.make_template("Push Day", [self.bench, self.squat])
        url = reverse("training:template-edit", args=[template.pk])
        self.act(url, [row(self.bench), row(self.squat)], "remove:0", name="Renamed")
        self.act(url, [row(self.bench), row(self.squat)], "up:1")
        template.refresh_from_db()
        self.assertEqual(template.name, "Push Day")
        self.assertEqual(
            list(template.exercises.order_by("template_items__position")),
            [self.bench, self.squat],
        )


class SaveTemplateTests(TemplateTestCase):
    def test_edit_saves_new_order_with_renumbered_positions(self):
        template = self.make_template("Push Day", [self.bench, self.squat, self.row_])
        self.client.post(
            reverse("training:template-edit", args=[template.pk]),
            editor_data("Push Day", [row(self.row_, sets="5"), row(self.bench)]),
        )
        items = list(template.items.all())
        self.assertEqual(
            [(i.exercise, i.position, i.set_count) for i in items],
            [(self.row_, 1, 5), (self.bench, 2, 3)],
        )

    def test_edit_form_shows_saved_values(self):
        template = self.make_template("Push Day", [self.bench])
        template.items.update(rpe_min=Decimal("7.5"), rpe_max=Decimal(8))
        response = self.client.get(
            reverse("training:template-edit", args=[template.pk])
        )
        self.assertContains(response, 'value="Push Day"')
        self.assertContains(response, 'value="7.5"')
        self.assertContains(response, 'value="8"')  # stored 8.0, shown as typed
        self.assertContains(response, "Barbell Bench Press")


class RelationshipTests(TemplateTestCase):
    def test_many_to_many_through_template_exercise(self):
        push = self.make_template("Push", [self.bench, self.squat])
        legs = self.make_template("Legs", [self.squat])
        self.assertEqual(set(push.exercises.all()), {self.bench, self.squat})
        self.assertEqual(set(self.squat.templates.all()), {push, legs})
        self.assertEqual(list(self.bench.templates.all()), [push])

    def test_deleting_a_template_deletes_only_its_rows(self):
        push = self.make_template("Push", [self.bench, self.squat])
        legs = self.make_template("Legs", [self.squat])
        response = self.client.post(reverse("training:template-delete", args=[push.pk]))
        self.assertRedirects(response, reverse("training:workout"))
        self.assertFalse(WorkoutTemplate.objects.filter(pk=push.pk).exists())
        self.assertFalse(TemplateExercise.objects.filter(template_id=push.pk).exists())
        self.assertTrue(Exercise.objects.filter(pk=self.bench.pk).exists())
        self.assertEqual(list(legs.exercises.all()), [self.squat])

    def test_delete_requires_post(self):
        push = self.make_template("Push", [self.bench])
        response = self.client.get(reverse("training:template-delete", args=[push.pk]))
        self.assertEqual(response.status_code, 405)
        self.assertTrue(WorkoutTemplate.objects.filter(pk=push.pk).exists())


class WorkoutTabTests(TemplateTestCase):
    def test_cards_in_the_users_order_with_counts_and_exercise_names(self):
        # Templates follow the user's own order (Move up / Move down), not A–Z;
        # equal positions fall back to creation order.
        self.make_template("pull", [self.row_])
        self.make_template("Legs", [self.squat, self.bench])
        response = self.client.get(reverse("training:workout"))
        self.assertEqual(
            [t.name for t in response.context["templates"]], ["pull", "Legs"]
        )
        self.assertContains(response, "2 exercises · 6 sets")
        self.assertContains(response, "1 exercise · 3 sets")
        self.assertContains(response, "Back Squat")
        # Delete is confirmed in a dialog that posts to the delete URL.
        self.assertContains(response, 'data-bs-toggle="modal"')

    def test_empty_state(self):
        response = self.client.get(reverse("training:workout"))
        self.assertContains(response, "No templates yet.")
        self.assertContains(response, reverse("training:template-create"))

    def test_cards_use_a_fixed_number_of_queries(self):
        for n in range(5):
            self.make_template(f"T{n}", [self.bench, self.squat])
        with self.assertNumQueries(5):  # session, user, active workout, templates, rows
            self.client.get(reverse("training:workout"))


class PickerTests(TemplateTestCase):
    def test_search_and_added_marks(self):
        url = reverse("training:template-create")
        response = self.client.get(
            url,
            {"picker": "1", "q": "bench", "rows-0-exercise": self.bench.pk},
            headers=HTMX,
        )
        self.assertContains(response, "Incline Barbell Bench Press")
        self.assertNotContains(response, "Back Squat")
        # Already-added exercises are shown as "Added" and can't be picked.
        self.assertContains(response, "Added", count=1)
        self.assertNotContains(response, f"add:{self.bench.pk}")


class ArchiveAndRestoreInTemplatesTests(TemplateTestCase):
    def test_archive_keeps_row_and_restore_clears_the_warning(self):
        pin = Exercise.objects.create(
            owner=self.user, name="Pin Press", muscle_group="chest", equipment="barbell"
        )
        template = self.make_template("Push", [self.bench, pin])
        template.items.filter(exercise=pin).update(
            set_count=4,
            rep_min=3,
            rep_max=5,
            rpe_min=Decimal(8),
            rpe_max=Decimal(9),
        )

        def pin_row():
            item = template.items.get(exercise=pin)
            return (
                item.pk,
                item.position,
                item.set_count,
                item.rep_min,
                item.rep_max,
                item.rpe_min,
                item.rpe_max,
            )

        before = pin_row()
        self.client.post(reverse("training:exercise-delete", args=[pin.pk]))
        self.assertEqual(pin_row(), before)
        workout = self.client.get(reverse("training:workout"))
        self.assertContains(
            workout, "Remove or replace archived exercises before starting."
        )

        self.client.post(reverse("training:exercise-restore", args=[pin.pk]))
        self.assertEqual(pin_row(), before)
        workout = self.client.get(reverse("training:workout"))
        self.assertNotContains(workout, "(archived)")
        self.assertNotContains(workout, "Remove or replace archived exercises")

    def test_edit_page_marks_archived_exercise(self):
        pin = Exercise.objects.create(
            owner=self.user,
            name="Pin Press",
            muscle_group="chest",
            equipment="barbell",
            is_archived=True,
        )
        template = self.make_template("Push", [pin])
        response = self.client.get(
            reverse("training:template-edit", args=[template.pk])
        )
        self.assertContains(response, "Pin Press (archived)")


class AccountDeletionWithTemplatesTests(TemplateTestCase):
    def test_account_deletion_works_when_templates_use_custom_exercises(self):
        pin = Exercise.objects.create(
            owner=self.user, name="Pin Press", muscle_group="chest", equipment="barbell"
        )
        self.make_template("Push", [pin, self.bench])
        response = self.client.post(reverse("accounts:delete"), {"password": PASSWORD})
        self.assertRedirects(response, reverse("accounts:login"))
        self.assertFalse(User.objects.filter(pk=self.user.pk).exists())
        self.assertFalse(WorkoutTemplate.objects.exists())
        self.assertFalse(Exercise.objects.filter(pk=pin.pk).exists())
        self.assertTrue(Exercise.objects.filter(pk=self.bench.pk).exists())
