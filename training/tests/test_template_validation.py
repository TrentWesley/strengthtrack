from django.contrib.auth import get_user_model
from django.db import IntegrityError, transaction
from django.test import TestCase
from django.urls import reverse

from training.models import Exercise, TemplateExercise, WorkoutTemplate

User = get_user_model()
PASSWORD = "squat-bench-dead-2026"


def editor_data(name, rows):
    """POST data for the template editor's Save."""
    data = {"name": name, "rows-TOTAL_FORMS": len(rows), "rows-INITIAL_FORMS": 0}
    for i, row in enumerate(rows):
        for field, value in row.items():
            data[f"rows-{i}-{field}"] = value
    return data


def row(exercise, sets="3", reps=("8", "12"), rpe=("", "")):
    return {
        "exercise": exercise.pk,
        "set_count": sets,
        "rep_min": reps[0],
        "rep_max": reps[1],
        "rpe_min": rpe[0],
        "rpe_max": rpe[1],
    }


class TemplateValidationTests(TestCase):
    def test_template_targets_follow_prd_validation_rules(self):
        user = User.objects.create_user("lifter@example.com", PASSWORD)
        self.client.force_login(user)
        url = reverse("training:template-create")
        bench = Exercise.objects.get(name="Barbell Bench Press")
        squat = Exercise.objects.get(name="Back Squat")

        invalid = [
            ([row(bench, sets="0")], "Sets must be 1 to 20."),
            ([row(bench, sets="21")], "Sets must be 1 to 20."),
            (
                [row(bench, reps=("0", "5"))],
                "Reps must be a whole number from 1 to 100.",
            ),
            (
                [row(bench, reps=("5", "101"))],
                "Reps must be a whole number from 1 to 100.",
            ),
            ([row(bench, reps=("12", "8"))], "The low end can’t exceed the high end."),
            ([row(bench, rpe=("8", ""))], "Fill both RPE boxes or neither."),
            ([row(bench, rpe=("10.3", "10.3"))], "RPE must be 1–10 in 0.5 steps."),
            ([row(bench, rpe=("0.5", "8"))], "RPE must be 1–10 in 0.5 steps."),
            ([row(bench, rpe=("9", "10.5"))], "RPE must be 1–10 in 0.5 steps."),
            ([row(bench, rpe=("9", "8"))], "The low end can’t exceed the high end."),
            ([], "Add at least one exercise."),
            (
                [row(bench), row(bench)],
                "Barbell Bench Press is already in this template.",
            ),
        ]
        for rows, message in invalid:
            WorkoutTemplate.objects.all().delete()  # leftovers from a failed case
            with self.subTest(message=message, rows=rows):
                response = self.client.post(url, editor_data("Push Day", rows))
                self.assertFalse(WorkoutTemplate.objects.exists())
                self.assertContains(response, message)

        # A single target is the same number in both boxes; RPE is optional.
        WorkoutTemplate.objects.all().delete()
        response = self.client.post(
            url,
            editor_data(
                "Push Day",
                [
                    row(bench, reps=("5", "5"), rpe=("7.5", "8.5")),
                    row(squat, sets="20"),
                ],
            ),
        )
        self.assertRedirects(response, reverse("training:workout"))
        items = WorkoutTemplate.objects.get(user=user).items.all()
        self.assertEqual(
            [
                (i.exercise.name, i.position, i.set_count, i.rep_min, i.rep_max)
                for i in items
            ],
            [("Barbell Bench Press", 1, 3, 5, 5), ("Back Squat", 2, 20, 8, 12)],
        )
        self.assertEqual((str(items[0].rpe_min), items[1].rpe_min), ("7.5", None))

        # The database enforces the same rules when forms are bypassed.
        template = WorkoutTemplate.objects.get(user=user)
        deadlift = Exercise.objects.get(name="Deadlift")
        good = {"set_count": 3, "rep_min": 5, "rep_max": 5}
        for bad in (
            {"exercise": bench, **good},  # duplicate exercise
            {"exercise": deadlift, **good, "set_count": 0},
            {"exercise": deadlift, **good, "rep_min": 6},  # min > max
            {"exercise": deadlift, **good, "rep_max": 101},
            {"exercise": deadlift, **good, "rpe_min": 8},  # only one RPE box
            {"exercise": deadlift, **good, "rpe_min": 9, "rpe_max": 8},
            {"exercise": deadlift, **good, "rpe_min": 8, "rpe_max": 11},
        ):
            with (
                self.subTest(database=bad),
                self.assertRaises(IntegrityError),
                transaction.atomic(),
            ):
                TemplateExercise.objects.create(template=template, position=9, **bad)

    def test_invalid_edit_leaves_saved_template_unchanged(self):
        user = User.objects.create_user("lifter@example.com", PASSWORD)
        self.client.force_login(user)
        bench = Exercise.objects.get(name="Barbell Bench Press")
        squat = Exercise.objects.get(name="Back Squat")
        self.client.post(
            reverse("training:template-create"),
            editor_data("Push Day", [row(bench, rpe=("7", "8")), row(squat)]),
        )
        template = WorkoutTemplate.objects.get(user=user)

        def snapshot():
            template.refresh_from_db()
            return template.name, [
                (
                    i.exercise_id,
                    i.position,
                    i.set_count,
                    i.rep_min,
                    i.rep_max,
                    i.rpe_min,
                    i.rpe_max,
                )
                for i in template.items.all()
            ]

        before = snapshot()
        # New name, reordered, one valid change and one invalid row: nothing is saved.
        response = self.client.post(
            reverse("training:template-edit", args=[template.pk]),
            editor_data(
                "Renamed", [row(squat, sets="5"), row(bench, reps=("12", "8"))]
            ),
        )
        self.assertContains(response, "The low end can’t exceed the high end.")
        self.assertEqual(snapshot(), before)
        # The page re-renders what was typed, so nothing entered is lost.
        self.assertContains(response, 'value="Renamed"')
