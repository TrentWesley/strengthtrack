import copy
import datetime
from decimal import Decimal

from django.contrib.auth import get_user_model
from django.db import transaction
from django.test import TestCase
from django.urls import reverse

from training.forms import WEIGHT_ERROR
from training.models import (
    Exercise,
    SessionExercise,
    SessionSet,
    TemplateExercise,
    WorkoutSession,
    WorkoutTemplate,
)
from training.services import (
    Record,
    add_exercise,
    official_records,
    previous_performance,
    start_empty_session,
)

User = get_user_model()
PASSWORD = "squat-bench-dead-2026"
JAN1 = datetime.datetime(2026, 1, 1, 18, tzinfo=datetime.UTC)


def edit_post(name, rows):
    """POST data for the edit form. ``rows`` are exercise rows, each with
    ``sets``; ``id`` is None for rows added in edit mode."""
    data = {"name": name}
    sets = []
    for index, row in enumerate(rows):
        data[f"ex-{index}-id"] = row.get("id") or ""
        data[f"ex-{index}-exercise"] = row["exercise"]
        if row.get("remove"):
            data[f"ex-{index}-remove"] = "on"
        sets.extend({**s, "ex": index} for s in row["sets"])
    for index, s in enumerate(sets):
        prefix = f"set-{index}-"
        data[prefix + "id"] = s.get("id") or ""
        data[prefix + "ex"] = s["ex"]
        for field in ("weight", "reps", "rpe"):
            data[prefix + field] = s.get(field, "")
        for flag in ("done", "remove", "remove_video"):
            if s.get(flag):
                data[prefix + flag] = "on"
    for prefix, count in (("ex", len(rows)), ("set", len(sets))):
        data |= {
            f"{prefix}-TOTAL_FORMS": count,
            f"{prefix}-INITIAL_FORMS": 0,
            f"{prefix}-MIN_NUM_FORMS": 0,
            f"{prefix}-MAX_NUM_FORMS": 1000,
        }
    return data


class SaveChangesTests(TestCase):
    def setUp(self):
        self.alice = User.objects.create_user("alice@example.com", PASSWORD)
        self.client.force_login(self.alice)
        names = ["Barbell Bench Press", "Barbell Row", "Back Squat", "Deadlift"]
        self.bench, self.row, self.squat, self.deadlift = (
            Exercise.objects.get(name=n) for n in names
        )
        self.ohp = Exercise.objects.get(name="Overhead Press")

    def finished(self, plan):
        """A finished Jan 1 workout; ``plan`` maps exercise -> [(w, r, rpe, order)]."""
        session = WorkoutSession.objects.create(
            user=self.alice,
            name="Push",
            started_at=JAN1,
            finished_at=JAN1 + datetime.timedelta(hours=1),
            check_counter=max(o for rows in plan.values() for *_, o in rows),
        )
        for position, (exercise, rows) in enumerate(plan.items(), start=1):
            item = SessionExercise.objects.create(
                session=session, exercise=exercise, position=position
            )
            for n, (weight, reps, rpe, order) in enumerate(rows, start=1):
                SessionSet.objects.create(
                    session_exercise=item,
                    position=n,
                    weight=Decimal(weight),
                    reps=reps,
                    rpe=None if rpe is None else Decimal(rpe),
                    is_completed=True,
                    completed_order=order,
                )
        return session

    def test_save_changes_applies_every_staged_edit_in_one_save(self):
        session = self.finished(
            {
                self.bench: [
                    ("200", 5, None, 1),
                    ("210", 5, None, 2),
                    ("220", 3, None, 4),
                ],
                self.row: [("100", 8, None, 3)],
                self.squat: [("300", 5, None, 5)],
            }
        )
        bench_item, row_item, squat_item = session.items.order_by("position")
        b1, b2, b3 = bench_item.sets.order_by("position")
        (r1,) = row_item.sets.all()
        (q1,) = squat_item.sets.all()

        # The form as posted: Back Squat moved to the top; bench set 1 edited,
        # set 2 marked for removal, set 3 unchecked, a new checked set added;
        # Barbell Row marked for removal; Deadlift added with a checked set;
        # Overhead Press added but left with only an empty unchecked set.
        rows = [
            {
                "id": squat_item.pk,
                "exercise": self.squat.pk,
                "sets": [{"id": q1.pk, "weight": "300", "reps": "5", "done": True}],
            },
            {
                "id": bench_item.pk,
                "exercise": self.bench.pk,
                "sets": [
                    {
                        "id": b1.pk,
                        "weight": "205",
                        "reps": "5",
                        "rpe": "8",
                        "done": True,
                    },
                    {
                        "id": b2.pk,
                        "weight": "210",
                        "reps": "5",
                        "done": True,
                        "remove": True,
                    },
                    {"id": b3.pk, "weight": "220", "reps": "3"},
                    {"weight": "230", "reps": "2", "done": True},
                ],
            },
            {
                "id": row_item.pk,
                "exercise": self.row.pk,
                "remove": True,
                "sets": [{"id": r1.pk, "weight": "100", "reps": "8", "done": True}],
            },
            {
                "exercise": self.deadlift.pk,
                "sets": [{"weight": "315", "reps": "5", "done": True}],
            },
            {"exercise": self.ohp.pk, "sets": [{}]},
        ]
        url = reverse("training:history-edit", args=[session.pk])
        response = self.client.post(url, edit_post("Push Day", rows))
        self.assertRedirects(
            response, reverse("training:history-detail", args=[session.pk])
        )

        session.refresh_from_db()
        self.assertEqual(session.name, "Push Day")
        # Timestamps are kept.
        self.assertEqual(
            (session.started_at, session.finished_at),
            (JAN1, JAN1 + datetime.timedelta(hours=1)),
        )
        # Positions renumbered 1..n; kept sets keep their completion order and
        # newly checked sets get the next numbers, in display order.
        saved = [
            (
                item.position,
                item.exercise.name,
                [
                    (
                        s.position,
                        s.weight,
                        s.reps,
                        s.rpe,
                        s.is_completed,
                        s.completed_order,
                    )
                    for s in item.sets.order_by("position")
                ],
            )
            for item in session.items.order_by("position")
        ]
        self.assertEqual(
            saved,
            [
                (1, "Back Squat", [(1, 300, 5, None, True, 5)]),
                (
                    2,
                    "Barbell Bench Press",
                    [(1, 205, 5, 8, True, 1), (2, 230, 2, None, True, 6)],
                ),
                (3, "Deadlift", [(1, 315, 5, None, True, 7)]),
            ],
        )
        self.assertEqual(session.check_counter, 7)
        # Kept rows are updated in place; removed and unchecked rows are gone.
        self.assertEqual(bench_item.sets.get(position=1).pk, b1.pk)
        self.assertFalse(
            SessionSet.objects.filter(pk__in=[b2.pk, b3.pk, r1.pk]).exists()
        )
        self.assertFalse(SessionExercise.objects.filter(pk=row_item.pk).exists())

        # Records and previous performance follow the saved workout.
        jan1 = JAN1.date()
        self.assertEqual(
            official_records(self.alice, self.bench)["Heaviest"],
            Record(Decimal(230), jan1),
        )
        self.assertEqual(official_records(self.alice, self.row), {})
        nxt = start_empty_session(self.alice)
        add_exercise(nxt, self.bench)
        self.assertEqual(
            previous_performance(self.alice, nxt)[self.bench.pk].rows,
            {1: "205 × 5 @8", 2: "230 × 2"},
        )


class EditModeWritesNothingTests(TestCase):
    def setUp(self):
        self.alice = User.objects.create_user("alice@example.com", PASSWORD)
        self.bob = User.objects.create_user("bob@example.com", PASSWORD)
        self.client.force_login(self.alice)
        # A crash must show up as a 500 response, not end the test.
        self.client.raise_request_exception = False
        self.bench = Exercise.objects.get(name="Barbell Bench Press")
        self.row = Exercise.objects.get(name="Barbell Row")
        self.deadlift = Exercise.objects.get(name="Deadlift")
        self.archived = Exercise.objects.create(
            owner=self.alice,
            name="Old Press",
            muscle_group="chest",
            equipment="barbell",
            is_archived=True,
        )
        self.bobs = Exercise.objects.create(
            owner=self.bob, name="Bob Press", muscle_group="chest", equipment="barbell"
        )
        self.session = self.finished(JAN1, {self.bench: 2, self.row: 1})
        self.other = self.finished(JAN1 + datetime.timedelta(days=1), {self.row: 1})
        template = WorkoutTemplate.objects.create(user=self.alice, name="Push")
        TemplateExercise.objects.create(
            template=template,
            exercise=self.bench,
            position=1,
            set_count=3,
            rep_min=5,
            rep_max=5,
        )
        self.url = reverse("training:history-edit", args=[self.session.pk])

    def finished(self, start, plan):
        session = WorkoutSession.objects.create(
            user=self.alice,
            name="Push",
            started_at=start,
            finished_at=start + datetime.timedelta(hours=1),
            check_counter=sum(plan.values()),
        )
        order = 0
        for position, (exercise, count) in enumerate(plan.items(), start=1):
            item = SessionExercise.objects.create(
                session=session, exercise=exercise, position=position
            )
            for n in range(1, count + 1):
                order += 1
                SessionSet.objects.create(
                    session_exercise=item,
                    position=n,
                    weight=Decimal(100 + n),
                    reps=5,
                    is_completed=True,
                    completed_order=order,
                )
        return session

    def snapshot(self):
        """Every stored value edit mode could touch, templates included."""
        return (
            list(WorkoutSession.objects.order_by("pk").values()),
            list(SessionExercise.objects.order_by("pk").values()),
            list(SessionSet.objects.order_by("pk").values()),
            list(TemplateExercise.objects.order_by("pk").values()),
            list(WorkoutTemplate.objects.order_by("pk").values()),
        )

    def rows(self):
        """The workout as the edit form shows it (a fresh copy each time)."""
        bench_item, row_item = self.session.items.order_by("position")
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
                    for s in item.sets.order_by("position")
                ],
            }
            for item in (bench_item, row_item)
        ]

    def test_only_a_fully_valid_save_writes_anything(self):
        before = self.snapshot()

        # Opening edit mode, the picker, and the unsaved actions write nothing.
        self.assertEqual(self.client.get(self.url).status_code, 200)
        picker = self.client.get(
            self.url, {"picker": "1"}, headers={"HX-Request": "true"}
        )
        self.assertEqual(picker.status_code, 200)
        for action in ("addset:0", f"add:{self.deadlift.pk}", "up:1", "down:0"):
            with self.subTest(action=action):
                data = edit_post("Renamed", self.rows()) | {"action": action}
                response = self.client.post(
                    self.url, data, headers={"HX-Request": "true"}
                )
                self.assertEqual(response.status_code, 200)
                self.assertEqual(self.snapshot(), before)

        other_set = self.other.items.get().sets.get()
        other_item = self.other.items.get()

        form_rows = self.rows()

        def edit(change):
            rows = copy.deepcopy(form_rows)
            name = change(rows) or "Renamed"
            return edit_post(name, rows)

        def set_field(field, value):
            def change(rows):
                rows[0]["sets"][0][field] = value

            return change

        def add_row(exercise):
            def change(rows):
                rows.append(
                    {
                        "exercise": exercise,
                        "sets": [{"weight": "50", "reps": "5", "done": True}],
                    }
                )

            return change

        def uncheck_all(rows):
            for row in rows:
                for s in row["sets"]:
                    s["done"] = False

        def remove_all(rows):
            for row in rows:
                row["remove"] = True

        def rename_blank(rows):
            return " "

        def foreign_set(rows):
            rows[0]["sets"][0]["id"] = other_set.pk

        def duplicate_set(rows):
            rows[0]["sets"][1]["id"] = rows[0]["sets"][0]["id"]

        def set_moved_to_other_row(rows):
            rows[1]["sets"].append(rows[0]["sets"].pop())

        def foreign_row(rows):
            rows[1]["id"] = other_item.pk

        def duplicate_row(rows):
            rows[1]["id"] = rows[0]["id"]

        def row_exercise_swapped(rows):
            rows[0]["exercise"] = self.deadlift.pk

        refused = [  # (case, change, status, message or None)
            ("weight not a number", set_field("weight", "abc"), 422, None),
            ("reps 0", set_field("reps", "0"), 422, None),
            ("RPE 7.3", set_field("rpe", "7.3"), 422, None),
            ("checked without reps", set_field("reps", ""), 422, None),
            ("blank name", rename_blank, 422, None),
            ("every set unchecked", uncheck_all, 422, "Delete the workout instead."),
            ("every exercise removed", remove_all, 422, "Delete the workout instead."),
            (
                "duplicate exercise",
                add_row(self.bench.pk),
                422,
                "already in this workout",
            ),
            ("archived exercise", add_row(self.archived.pk), 422, None),
            ("other user's exercise", add_row(self.bobs.pk), 422, None),
            ("unknown exercise", add_row(999999), 422, None),
            ("set from another workout", foreign_set, 404, None),
            ("duplicate set id", duplicate_set, 404, None),
            ("set moved to another exercise", set_moved_to_other_row, 404, None),
            ("exercise row from another workout", foreign_row, 404, None),
            ("duplicate exercise row id", duplicate_row, 404, None),
            ("exercise of a stored row swapped", row_exercise_swapped, 404, None),
        ]
        for case, change, status, message in refused:
            # Each attempt runs in a savepoint that is rolled back, so a save
            # wrongly accepted here can't affect the cases after it.
            with self.subTest(case), transaction.atomic():
                response = self.client.post(self.url, edit(change))
                self.assertEqual(response.status_code, status)
                if message:
                    self.assertContains(response, message, status_code=status)
                self.assertEqual(self.snapshot(), before)
                transaction.set_rollback(True)

        # An exercise archived after the workout stays editable.
        self.bench.is_archived = True
        self.bench.save()
        response = self.client.post(self.url, edit(lambda rows: None))
        self.assertEqual(response.status_code, 302)
        self.session.refresh_from_db()
        self.assertEqual(self.session.name, "Renamed")

    def test_refused_save_shows_typed_values_and_staged_removals(self):
        rows = self.rows()
        rows[0]["sets"][0]["weight"] = "abc"  # invalid
        rows[0]["sets"][1]["weight"] = "187.5"  # typed, valid
        rows[0]["sets"][1]["remove"] = True  # staged removal
        rows[1]["remove"] = True
        response = self.client.post(self.url, edit_post("New name", rows))
        self.assertEqual(response.status_code, 422)
        body = response.content.decode()
        self.assertIn('value="abc"', body)
        self.assertIn('value="187.5"', body)
        self.assertIn('value="New name"', body)
        self.assertIn('data-dirty="1"', body)  # Cancel will ask first
        self.assertIn('name="set-1-remove" checked', body)
        self.assertIn('name="ex-1-remove" checked', body)
        self.assertIn(WEIGHT_ERROR, body)
