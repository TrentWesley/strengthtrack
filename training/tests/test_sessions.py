"""Regular (non-TDD) tests for Phase 4 workout sessions."""

from decimal import Decimal

from django.contrib.auth import get_user_model
from django.test import TestCase
from django.urls import reverse
from django.utils import timezone

from training.models import (
    Exercise,
    SessionExercise,
    SessionSet,
    TemplateExercise,
    WorkoutSession,
    WorkoutTemplate,
)
from training.services import start_session

User = get_user_model()
PASSWORD = "squat-bench-dead-2026"
HTMX = {"HX-Request": "true"}


class SessionTestCase(TestCase):
    def setUp(self):
        self.user = User.objects.create_user("lifter@example.com", PASSWORD)
        self.client.force_login(self.user)
        self.bench = Exercise.objects.get(name="Barbell Bench Press")
        self.template = self.make_template(self.user, [self.bench])

    def make_template(self, user, exercises, name="Push Day"):
        template = WorkoutTemplate.objects.create(user=user, name=name)
        for position, exercise in enumerate(exercises, start=1):
            TemplateExercise.objects.create(
                template=template,
                exercise=exercise,
                position=position,
                set_count=2,
                rep_min=5,
                rep_max=5,
            )
        return template

    def finished_session(self, user, exercise):
        """A finished session with one checked set of ``exercise``."""
        session = WorkoutSession.objects.create(
            user=user, name="Old", finished_at=timezone.now()
        )
        item = SessionExercise.objects.create(
            session=session, exercise=exercise, position=1
        )
        SessionSet.objects.create(
            session_exercise=item,
            position=1,
            weight=Decimal(100),
            reps=5,
            is_completed=True,
            completed_order=1,
        )
        return session


class OwnershipTests(SessionTestCase):
    def test_other_users_sessions_and_templates_are_404_everywhere(self):
        alice = User.objects.create_user("alice@example.com", PASSWORD)
        alice_template = self.make_template(alice, [self.bench], name="Alice Day")
        alice_session = start_session(alice, alice_template)
        alice_set = SessionSet.objects.filter(
            session_exercise__session=alice_session
        ).first()
        old = self.finished_session(alice, self.bench)
        s, p = alice_session.pk, alice_set.pk
        requests = [
            ("get", reverse("training:session-detail", args=[s]), {}),
            ("post", reverse("training:set-update", args=[s, p]), {"weight": "1"}),
            ("post", reverse("training:set-check", args=[s, p]), {}),
            ("post", reverse("training:session-rename", args=[s]), {"name": "Mine"}),
            ("post", reverse("training:session-finish", args=[s]), {}),
            ("post", reverse("training:session-discard", args=[s]), {}),
            ("get", reverse("training:history-detail", args=[old.pk]), {}),
            ("post", reverse("training:session-start", args=[alice_template.pk]), {}),
        ]
        for method, url, data in requests:
            with self.subTest(url=url):
                response = getattr(self.client, method)(url, data, headers=HTMX)
                self.assertEqual(response.status_code, 404)
        alice_session.refresh_from_db()
        alice_set.refresh_from_db()
        self.assertEqual(
            (alice_session.name, alice_session.finished_at), ("Alice Day", None)
        )
        self.assertIsNone(alice_set.weight)
        self.assertFalse(WorkoutSession.objects.filter(user=self.user).exists())

    def test_set_of_another_session_is_404_even_with_own_session_id(self):
        mine = start_session(self.user, self.template)
        alice = User.objects.create_user("alice@example.com", PASSWORD)
        theirs = start_session(alice, self.make_template(alice, [self.bench]))
        their_set = SessionSet.objects.filter(session_exercise__session=theirs).first()
        url = reverse("training:set-update", args=[mine.pk, their_set.pk])
        self.assertEqual(self.client.post(url, {"weight": "1"}).status_code, 404)


class FinishedSessionTests(SessionTestCase):
    def test_completed_workout_cannot_be_changed_by_active_endpoints(self):
        session = self.finished_session(self.user, self.bench)
        session_set = SessionSet.objects.get(session_exercise__session=session)
        s, p = session.pk, session_set.pk
        for url, data in [
            (reverse("training:set-update", args=[s, p]), {"weight": "1"}),
            (reverse("training:set-check", args=[s, p]), {}),
            (reverse("training:session-rename", args=[s]), {"name": "New"}),
            (reverse("training:session-finish", args=[s]), {}),
            (reverse("training:session-discard", args=[s]), {}),
        ]:
            with self.subTest(url=url):
                self.assertEqual(
                    self.client.post(url, data, headers=HTMX).status_code, 404
                )
        session_set.refresh_from_db()
        self.assertEqual(
            (session_set.weight, session_set.is_completed), (Decimal(100), True)
        )
        # The session page sends a finished workout to its completed page.
        response = self.client.get(reverse("training:session-detail", args=[s]))
        self.assertRedirects(response, reverse("training:history-detail", args=[s]))

    def test_finish_leaves_template_unchanged(self):
        session = start_session(self.user, self.template)
        first = SessionSet.objects.filter(session_exercise__session=session).first()
        SessionSet.objects.filter(pk=first.pk).update(
            weight=100, reps=5, is_completed=True, completed_order=1
        )
        self.client.post(reverse("training:session-finish", args=[session.pk]))
        item = self.template.items.get()
        self.assertEqual(
            (item.exercise, item.set_count, item.rep_min), (self.bench, 2, 5)
        )


class DiscardTests(SessionTestCase):
    def test_discard_deletes_only_this_workout(self):
        old = self.finished_session(self.user, self.bench)
        session = start_session(self.user, self.template)
        page = self.client.get(reverse("training:session-detail", args=[session.pk]))
        self.assertContains(
            page, 'data-bs-target="#discard-dialog"'
        )  # confirmation first
        response = self.client.post(
            reverse("training:session-discard", args=[session.pk])
        )
        self.assertRedirects(response, reverse("training:workout") + "?list")
        self.assertFalse(WorkoutSession.objects.filter(pk=session.pk).exists())
        self.assertFalse(
            SessionSet.objects.filter(session_exercise__session_id=session.pk).exists()
        )
        self.assertTrue(WorkoutSession.objects.filter(pk=old.pk).exists())
        self.assertEqual(self.template.items.count(), 1)
        # A new workout can be started afterwards.
        self.client.post(reverse("training:session-start", args=[self.template.pk]))
        self.assertTrue(
            WorkoutSession.objects.filter(user=self.user, finished_at=None).exists()
        )

    def test_finish_and_discard_require_post(self):
        session = start_session(self.user, self.template)
        for name in ("session-finish", "session-discard"):
            with self.subTest(name):
                response = self.client.get(
                    reverse(f"training:{name}", args=[session.pk])
                )
                self.assertEqual(response.status_code, 405)
        session.refresh_from_db()
        self.assertIsNone(session.finished_at)


class RenameTests(SessionTestCase):
    def test_rename_autosaves_and_validates(self):
        session = start_session(self.user, self.template)
        url = reverse("training:session-rename", args=[session.pk])
        response = self.client.post(url, {"name": "Heavy Push"}, headers=HTMX)
        self.assertContains(response, "Saved")
        for bad in ("", "   ", "x" * 101):
            with self.subTest(bad=bad[:5]):
                response = self.client.post(url, {"name": bad}, headers=HTMX)
                self.assertEqual(response.status_code, 422)
                self.assertContains(
                    response, "Give the workout a name", status_code=422
                )
        session.refresh_from_db()
        self.assertEqual(session.name, "Heavy Push")


class WorkoutTabTests(SessionTestCase):
    def test_workout_tab_opens_active_workout_and_list_shows_resume(self):
        response = self.client.get(reverse("training:workout"))
        self.assertEqual(response.status_code, 200)
        self.assertNotContains(response, "Resume workout")
        self.assertNotContains(response, " disabled>Start workout</button>")

        session = start_session(self.user, self.template)
        detail = reverse("training:session-detail", args=[session.pk])
        self.assertRedirects(self.client.get(reverse("training:workout")), detail)

        listing = self.client.get(reverse("training:workout") + "?list")
        self.assertContains(listing, "Resume workout")
        self.assertContains(listing, f'href="{detail}"')
        self.assertContains(listing, " disabled>Start workout</button>")
        self.assertContains(listing, " disabled>Start an empty workout</button>")

    def test_active_workout_survives_logging_out_and_in(self):
        session = start_session(self.user, self.template)
        first = SessionSet.objects.filter(session_exercise__session=session).first()
        self.client.post(
            reverse("training:set-update", args=[session.pk, first.pk]),
            {"weight": "135"},
            headers=HTMX,
        )
        self.client.post(reverse("accounts:logout"))
        self.client.login(username="lifter@example.com", password=PASSWORD)
        response = self.client.get(reverse("training:workout"), follow=True)
        self.assertContains(response, 'value="135"')

    def test_logging_page_shows_targets_and_rows(self):
        self.template.items.update(rpe_min=Decimal("7.5"), rpe_max=Decimal(8))
        session = start_session(self.user, self.template)
        response = self.client.get(
            reverse("training:session-detail", args=[session.pk])
        )
        self.assertContains(response, "5 reps · RPE 7.5–8")
        self.assertContains(
            response, 'inputmode="decimal"', count=4
        )  # weight + RPE, 2 sets
        self.assertContains(response, 'inputmode="numeric"', count=2)
        self.assertNotContains(response, 'type="number"')


class RelationshipAndArchiveTests(SessionTestCase):
    def test_many_to_many_through_session_exercise(self):
        squat = Exercise.objects.get(name="Back Squat")
        template = self.make_template(self.user, [self.bench, squat], name="Full")
        session = start_session(self.user, template)
        self.assertEqual(set(session.exercises.all()), {self.bench, squat})
        self.assertEqual(list(squat.sessions.all()), [session])

    def test_custom_exercise_used_in_any_workout_is_archived(self):
        for finished in (False, True):
            with self.subTest(finished=finished):
                WorkoutSession.objects.filter(user=self.user).delete()
                pin = Exercise.objects.create(
                    owner=self.user,
                    name=f"Pin Press {finished}",
                    muscle_group="chest",
                    equipment="barbell",
                )
                if finished:
                    self.finished_session(self.user, pin)
                else:
                    start_session(self.user, self.make_template(self.user, [pin], "P"))
                    WorkoutTemplate.objects.filter(name="P").delete()  # session only
                detail = self.client.get(
                    reverse("training:exercise-detail", args=[pin.pk])
                )
                self.assertContains(detail, "so it will be archived")
                self.client.post(reverse("training:exercise-delete", args=[pin.pk]))
                pin.refresh_from_db()
                self.assertTrue(pin.is_archived)

    def test_account_deletion_works_with_workouts_using_custom_exercises(self):
        pin = Exercise.objects.create(
            owner=self.user, name="Pin Press", muscle_group="chest", equipment="barbell"
        )
        self.finished_session(self.user, pin)
        start_session(self.user, self.make_template(self.user, [pin], "P"))
        response = self.client.post(reverse("accounts:delete"), {"password": PASSWORD})
        self.assertRedirects(response, reverse("accounts:login"))
        self.assertFalse(WorkoutSession.objects.exists())
        self.assertFalse(Exercise.objects.filter(pk=pin.pk).exists())


class FinishOverHtmxTests(SessionTestCase):
    def test_htmx_finish_redirects_with_hx_redirect(self):
        session = start_session(self.user, self.template)
        url = reverse("training:session-finish", args=[session.pk])
        # Refused (nothing checked): back to the workout.
        response = self.client.post(url, headers=HTMX)
        detail = reverse("training:session-detail", args=[session.pk])
        self.assertEqual(response["HX-Redirect"], detail)
        first = SessionSet.objects.filter(session_exercise__session=session).first()
        SessionSet.objects.filter(pk=first.pk).update(
            weight=100, reps=5, is_completed=True, completed_order=1
        )
        response = self.client.post(url, headers=HTMX)
        self.assertEqual(
            response["HX-Redirect"],
            reverse("training:history-detail", args=[session.pk]),
        )
