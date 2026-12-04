"""Create the demo account with realistic training data (PRD FR-9).

``seed_demo`` creates ``demo@strengthtrack.test`` with three templates and four
weeks of finished workouts. It never touches any other account. If the demo
account already exists it is left unchanged unless ``--reset`` is given, which
replaces only the demo account's training data. An account using the demo
email whose password is not the demo password belongs to someone, so the
command refuses either way.
"""

import datetime
from decimal import Decimal

from django.contrib.auth import get_user_model
from django.core.management.base import BaseCommand, CommandError
from django.db import transaction
from django.utils import timezone

from training import services
from training.models import (
    Exercise,
    SessionSet,
    TemplateExercise,
    WorkoutSession,
    WorkoutTemplate,
)

DEMO_EMAIL = "demo@strengthtrack.test"
DEMO_PASSWORD = "demo-lifts-2026"

# Per template: (built-in exercise, sets, rep min, rep max, week-1 weight, weekly
# increase). Weight 0 is a bodyweight exercise.
PROGRAM = {
    "Push": [
        ("Barbell Bench Press", 3, 5, 8, 185, 5),
        ("Overhead Press", 3, 6, 8, 105, 2.5),
        ("Incline Dumbbell Press", 3, 8, 10, 60, 2.5),
        ("Dumbbell Lateral Raise", 3, 12, 15, 20, 0),
        ("Triceps Pushdown", 3, 10, 12, 50, 2.5),
    ],
    "Pull": [
        ("Deadlift", 3, 3, 5, 275, 10),
        ("Pull-Up", 3, 6, 10, 0, 0),
        ("Barbell Row", 3, 6, 8, 155, 5),
        ("Face Pull", 3, 12, 15, 40, 2.5),
        ("Barbell Curl", 3, 8, 10, 65, 2.5),
    ],
    "Legs": [
        ("Back Squat", 3, 5, 8, 225, 10),
        ("Romanian Deadlift", 3, 8, 10, 185, 5),
        ("Leg Press", 3, 10, 12, 360, 20),
        ("Lying Leg Curl", 3, 10, 12, 80, 5),
        ("Standing Calf Raise", 3, 12, 15, 120, 10),
    ],
}
WEEKS = 4
RENAMED = (3, "Legs", "Legs (short on time)")  # (week, template, workout name)


class Command(BaseCommand):
    help = "Create the demo account; --reset replaces its training data."

    def add_arguments(self, parser):
        parser.add_argument(
            "--reset",
            action="store_true",
            help="Replace the existing demo account's templates and workouts.",
        )

    def handle(self, *args, reset=False, **options):
        user = get_user_model().objects.filter(email=DEMO_EMAIL).first()
        if user and not user.check_password(DEMO_PASSWORD):
            raise CommandError(
                f"{DEMO_EMAIL} exists but does not use the demo password, so it "
                "may be a real account. Nothing was changed."
            )
        if user and not reset:
            self.stdout.write(
                "The demo account already exists and was left unchanged. "
                "Run with --reset to replace its training data."
            )
            self.print_login()
            return
        with transaction.atomic():
            if user:
                clear_training_data(user)
            else:
                user = get_user_model().objects.create_user(DEMO_EMAIL, DEMO_PASSWORD)
            create_demo_data(user)
        self.stdout.write(self.style.SUCCESS("Demo account ready."))
        self.print_login()

    def print_login(self):
        self.stdout.write(f"Email: {DEMO_EMAIL}\nPassword: {DEMO_PASSWORD}")


def clear_training_data(user):
    """Delete the demo user's workouts, templates, and custom exercises.

    Workouts go first because exercises are RESTRICT-protected; each deleted
    set's video file is removed after commit by the post_delete signal.
    """
    WorkoutSession.objects.filter(user=user).delete()
    WorkoutTemplate.objects.filter(user=user).delete()
    Exercise.objects.filter(owner=user).delete()


def create_demo_data(user):
    templates = {
        name: create_template(user, name, rows) for name, rows in PROGRAM.items()
    }
    today = timezone.localdate()
    for week in range(WEEKS):
        for day, name in enumerate(PROGRAM):
            # Push, Pull, Legs every other day; the last workout two days ago.
            days_ago = 27 - 7 * week - 2 * day
            log_workout(
                user, templates[name], week, today - datetime.timedelta(days_ago)
            )


def create_template(user, name, rows):
    position = list(PROGRAM).index(name) + 1  # Push, Pull, Legs
    template = WorkoutTemplate.objects.create(user=user, name=name, position=position)
    for position, (exercise, sets, rep_min, rep_max, *_) in enumerate(rows, 1):
        TemplateExercise.objects.create(
            template=template,
            exercise=Exercise.objects.get(owner=None, name=exercise),
            position=position,
            set_count=sets,
            rep_min=rep_min,
            rep_max=rep_max,
        )
    return template


def log_workout(user, template, week, date):
    """Start, log, and finish a workout through the services, then date it."""
    session = services.start_session(user, template)
    rows = {row[0]: row for row in PROGRAM[template.name]}
    sets = SessionSet.objects.filter(session_exercise__session=session).select_related(
        "session_exercise__exercise", "session_exercise__session"
    )
    for session_set in sets.order_by("session_exercise__position", "position"):
        _, count, rep_min, rep_max, weight, step = rows[
            session_set.session_exercise.exercise.name
        ]
        n = session_set.position
        services.save_set_field(
            session_set, "weight", Decimal(str(weight + step * week))
        )
        services.save_set_field(session_set, "reps", max(rep_min, rep_max - (n - 1)))
        if n == count:
            services.save_set_field(session_set, "rpe", Decimal("8.5"))
        services.toggle_set(session_set)
    if (week, template.name) == RENAMED[:2]:
        services.rename_session(session, RENAMED[2])
    services.finish_session(session)
    started = timezone.make_aware(
        datetime.datetime.combine(date, datetime.time(17, 30))
    )
    WorkoutSession.objects.filter(pk=session.pk).update(
        started_at=started, finished_at=started + datetime.timedelta(minutes=70)
    )
