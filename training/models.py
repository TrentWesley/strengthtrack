from django.conf import settings
from django.db import models
from django.db.models import F, Q
from django.db.models.functions import Lower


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
