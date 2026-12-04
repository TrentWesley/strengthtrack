from decimal import Decimal

from django.conf import settings
from django.db import models
from django.db.models import F, Q
from django.db.models.functions import Lower
from django.utils import timezone


def plain_number(value):
    """Show a stored decimal as typed: 8.0 -> "8", 7.5 -> "7.5", 225.50 -> "225.5"."""
    if value is None:
        return None
    if value == value.to_integral():
        return str(value.quantize(1))
    return str(value.normalize())


class Exercise(models.Model):
    """A built-in exercise (no owner) or a user's private custom exercise."""

    class MuscleGroup(models.TextChoices):
        CHEST = "chest", "Chest"
        BACK = "back", "Back"
        SHOULDERS = "shoulders", "Shoulders"
        BICEPS = "biceps", "Biceps"
        TRICEPS = "triceps", "Triceps"
        QUADS = "quads", "Quads"
        HAMSTRINGS = "hamstrings", "Hamstrings"
        GLUTES = "glutes", "Glutes"
        CALVES = "calves", "Calves"
        CORE = "core", "Core"

    class Equipment(models.TextChoices):
        BARBELL = "barbell", "Barbell"
        DUMBBELL = "dumbbell", "Dumbbell"
        MACHINE = "machine", "Machine"
        CABLE = "cable", "Cable"
        BODYWEIGHT = "bodyweight", "Bodyweight"
        OTHER = "other", "Other"

    owner = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        null=True,
        blank=True,
        related_name="custom_exercises",
    )
    name = models.CharField(max_length=100)
    muscle_group = models.CharField(max_length=20, choices=MuscleGroup)
    equipment = models.CharField(max_length=20, choices=Equipment)
    description = models.TextField(blank=True)
    is_archived = models.BooleanField(default=False)

    class Meta:
        constraints = (
            # Names are unique ignoring case per owner, and among built-ins (no
            # owner). A custom name clashing with a built-in is checked in the form.
            models.UniqueConstraint(
                Lower("name"), "owner", name="exercise_name_ci_unique_per_owner"
            ),
            models.UniqueConstraint(
                Lower("name"),
                condition=Q(owner__isnull=True),
                name="exercise_name_ci_unique_builtin",
            ),
        )

    def __str__(self):
        return self.name

    @property
    def is_builtin(self):
        return self.owner_id is None


class WorkoutTemplate(models.Model):
    """A reusable workout plan: an ordered list of exercises with targets."""

    user = models.ForeignKey(
        settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name="templates"
    )
    name = models.CharField(max_length=100)
    # The user's own order on the Workout tab (Move up / Move down).
    position = models.PositiveIntegerField(default=0)
    exercises = models.ManyToManyField(
        Exercise, through="TemplateExercise", related_name="templates"
    )

    def __str__(self):
        return self.name

    # These read the prefetched rows (see services.user_templates): no extra queries.
    @property
    def planned_sets(self):
        return sum(item.set_count for item in self.items.all())

    @property
    def has_archived(self):
        return any(item.exercise.is_archived for item in self.items.all())


class TemplateExercise(models.Model):
    """Intermediary row: one exercise in a template, with its position and targets."""

    template = models.ForeignKey(
        WorkoutTemplate, on_delete=models.CASCADE, related_name="items"
    )
    # RESTRICT (not PROTECT): a used exercise can't be deleted on its own, but
    # account deletion still works because these rows go in the same cascade.
    exercise = models.ForeignKey(
        Exercise, on_delete=models.RESTRICT, related_name="template_items"
    )
    position = models.PositiveSmallIntegerField()
    set_count = models.PositiveSmallIntegerField()
    rep_min = models.PositiveSmallIntegerField()
    rep_max = models.PositiveSmallIntegerField()
    rpe_min = models.DecimalField(max_digits=3, decimal_places=1, null=True, blank=True)
    rpe_max = models.DecimalField(max_digits=3, decimal_places=1, null=True, blank=True)

    class Meta:
        ordering = ("position",)
        constraints = (
            models.UniqueConstraint(
                fields=("template", "exercise"), name="template_exercise_unique"
            ),
            models.UniqueConstraint(
                fields=("template", "position"), name="template_position_unique"
            ),
            models.CheckConstraint(
                condition=Q(set_count__gte=1, set_count__lte=20),
                name="template_sets_1_to_20",
            ),
            models.CheckConstraint(
                condition=Q(
                    rep_min__gte=1, rep_max__lte=100, rep_min__lte=F("rep_max")
                ),
                name="template_reps_1_to_100_min_le_max",
            ),
            models.CheckConstraint(
                condition=Q(rpe_min__isnull=True, rpe_max__isnull=True)
                | Q(
                    # Explicit: SQL treats comparisons with NULL as passing.
                    rpe_min__isnull=False,
                    rpe_max__isnull=False,
                    rpe_min__gte=1,
                    rpe_max__lte=10,
                    rpe_min__lte=F("rpe_max"),
                ),
                name="template_rpe_both_or_neither_1_to_10_min_le_max",
            ),
        )

    def __str__(self):
        return f"{self.template}: {self.exercise}"


class WorkoutSession(models.Model):
    """One workout: active while ``finished_at`` is empty, then completed."""

    user = models.ForeignKey(
        settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name="sessions"
    )
    name = models.CharField(max_length=100)
    started_at = models.DateTimeField(default=timezone.now)
    finished_at = models.DateTimeField(null=True, blank=True)
    # Each check takes the next number, so sets can be ordered by when they were done.
    check_counter = models.PositiveIntegerField(default=0)
    exercises = models.ManyToManyField(
        Exercise, through="SessionExercise", related_name="sessions"
    )

    class Meta:
        constraints = (
            models.UniqueConstraint(
                fields=("user",),
                condition=Q(finished_at__isnull=True),
                name="one_active_session_per_user",
            ),
        )

    def __str__(self):
        return self.name

    @property
    def is_active(self):
        return self.finished_at is None


class SessionExercise(models.Model):
    """Intermediary row: one exercise in a session, with targets copied at start."""

    session = models.ForeignKey(
        WorkoutSession, on_delete=models.CASCADE, related_name="items"
    )
    # RESTRICT (not PROTECT), as for templates: account deletion still works.
    exercise = models.ForeignKey(
        Exercise, on_delete=models.RESTRICT, related_name="session_items"
    )
    position = models.PositiveSmallIntegerField()
    rep_min = models.PositiveSmallIntegerField(null=True, blank=True)
    rep_max = models.PositiveSmallIntegerField(null=True, blank=True)
    rpe_min = models.DecimalField(max_digits=3, decimal_places=1, null=True, blank=True)
    rpe_max = models.DecimalField(max_digits=3, decimal_places=1, null=True, blank=True)

    class Meta:
        ordering = ("position",)
        constraints = (
            models.UniqueConstraint(
                fields=("session", "exercise"), name="session_exercise_unique"
            ),
            models.CheckConstraint(
                condition=Q(rep_min__isnull=True, rep_max__isnull=True)
                | Q(
                    rep_min__isnull=False,
                    rep_max__isnull=False,
                    rep_min__gte=1,
                    rep_max__lte=100,
                    rep_min__lte=F("rep_max"),
                ),
                name="session_reps_target_valid",
            ),
            models.CheckConstraint(
                condition=Q(rpe_min__isnull=True, rpe_max__isnull=True)
                | Q(
                    rpe_min__isnull=False,
                    rpe_max__isnull=False,
                    rpe_min__gte=1,
                    rpe_max__lte=10,
                    rpe_min__lte=F("rpe_max"),
                ),
                name="session_rpe_target_valid",
            ),
        )

    def __str__(self):
        return f"{self.session}: {self.exercise}"

    @property
    def target_text(self):
        """Copied template targets, e.g. "8–12 reps · RPE 8"; empty if none."""
        parts = []
        if self.rep_min is not None:
            reps = (
                str(self.rep_min)
                if self.rep_min == self.rep_max
                else f"{self.rep_min}–{self.rep_max}"
            )
            parts.append(f"{reps} reps")
        if self.rpe_min is not None:
            low, high = plain_number(self.rpe_min), plain_number(self.rpe_max)
            parts.append(f"RPE {low}" if low == high else f"RPE {low}–{high}")
        return " · ".join(parts)


class SessionSet(models.Model):
    """One set. Weight is in pounds."""

    session_exercise = models.ForeignKey(
        SessionExercise, on_delete=models.CASCADE, related_name="sets"
    )
    position = models.PositiveSmallIntegerField()
    weight = models.DecimalField(max_digits=6, decimal_places=2, null=True, blank=True)
    reps = models.PositiveSmallIntegerField(null=True, blank=True)
    rpe = models.DecimalField(max_digits=3, decimal_places=1, null=True, blank=True)
    is_completed = models.BooleanField(default=False)
    completed_order = models.PositiveIntegerField(null=True, blank=True)
    # Private: stored under MEDIA_ROOT (private_media/) as videos/<uuid>.<ext>,
    # never routed; served only by the ownership-checked playback view.
    video = models.FileField(upload_to="videos/", blank=True)

    class Meta:
        ordering = ("position",)
        constraints = (
            models.CheckConstraint(
                condition=Q(weight__isnull=True)
                | Q(weight__gte=0, weight__lte=Decimal("9999.99")),
                name="set_weight_0_to_9999_99",
            ),
            models.CheckConstraint(
                condition=Q(reps__isnull=True) | Q(reps__gte=1, reps__lte=100),
                name="set_reps_1_to_100",
            ),
            models.CheckConstraint(
                condition=Q(rpe__isnull=True) | Q(rpe__gte=1, rpe__lte=10),
                name="set_rpe_1_to_10",
            ),
            # Checked: weight, reps, and a check order. Unchecked: no check order.
            models.CheckConstraint(
                condition=Q(is_completed=False, completed_order__isnull=True)
                | Q(
                    is_completed=True,
                    weight__isnull=False,
                    reps__isnull=False,
                    completed_order__isnull=False,
                ),
                name="set_checked_has_weight_reps_and_order",
            ),
        )

    def __str__(self):
        return f"{self.session_exercise} set {self.position}"
