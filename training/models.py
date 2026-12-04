from django.conf import settings
from django.db import models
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
                condition=models.Q(owner__isnull=True),
                name="exercise_name_ci_unique_builtin",
            ),
        )

    def __str__(self):
        return self.name

    @property
    def is_builtin(self):
        return self.owner_id is None
