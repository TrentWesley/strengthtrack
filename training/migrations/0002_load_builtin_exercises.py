"""Load the 75 built-in exercises (approved by the user in Phase 2).

The list is kept here, not imported from app code, so this migration always
loads the same data no matter how the app changes later.
"""

from django.db import migrations

# (name, muscle group, equipment)
BUILTIN_EXERCISES = [
    # Chest (10)
    ("Barbell Bench Press", "chest", "barbell"),
    ("Incline Barbell Bench Press", "chest", "barbell"),
    ("Decline Barbell Bench Press", "chest", "barbell"),
    ("Dumbbell Bench Press", "chest", "dumbbell"),
    ("Incline Dumbbell Press", "chest", "dumbbell"),
    ("Dumbbell Fly", "chest", "dumbbell"),
    ("Machine Chest Press", "chest", "machine"),
    ("Cable Crossover", "chest", "cable"),
    ("Push-Up", "chest", "bodyweight"),
    ("Dip", "chest", "bodyweight"),
    # Back (10)
    ("Deadlift", "back", "barbell"),
    ("Barbell Row", "back", "barbell"),
    ("Pendlay Row", "back", "barbell"),
    ("T-Bar Row", "back", "barbell"),
    ("One-Arm Dumbbell Row", "back", "dumbbell"),
    ("Chest-Supported Machine Row", "back", "machine"),
    ("Lat Pulldown", "back", "cable"),
    ("Seated Cable Row", "back", "cable"),
    ("Pull-Up", "back", "bodyweight"),
    ("Chin-Up", "back", "bodyweight"),
    # Shoulders (9)
    ("Overhead Press", "shoulders", "barbell"),
    ("Push Press", "shoulders", "barbell"),
    ("Seated Dumbbell Shoulder Press", "shoulders", "dumbbell"),
    ("Arnold Press", "shoulders", "dumbbell"),
    ("Dumbbell Lateral Raise", "shoulders", "dumbbell"),
    ("Machine Shoulder Press", "shoulders", "machine"),
    ("Reverse Pec Deck", "shoulders", "machine"),
    ("Cable Lateral Raise", "shoulders", "cable"),
    ("Face Pull", "shoulders", "cable"),
    # Biceps (7)
    ("Barbell Curl", "biceps", "barbell"),
    ("EZ-Bar Curl", "biceps", "barbell"),
    ("Dumbbell Curl", "biceps", "dumbbell"),
    ("Hammer Curl", "biceps", "dumbbell"),
    ("Incline Dumbbell Curl", "biceps", "dumbbell"),
    ("Machine Preacher Curl", "biceps", "machine"),
    ("Cable Curl", "biceps", "cable"),
    # Triceps (7)
    ("Close-Grip Bench Press", "triceps", "barbell"),
    ("Skull Crusher", "triceps", "barbell"),
    ("Overhead Dumbbell Triceps Extension", "triceps", "dumbbell"),
    ("Machine Triceps Extension", "triceps", "machine"),
    ("Triceps Pushdown", "triceps", "cable"),
    ("Overhead Cable Triceps Extension", "triceps", "cable"),
    ("Bench Dip", "triceps", "bodyweight"),
    # Quads (9)
    ("Back Squat", "quads", "barbell"),
    ("Front Squat", "quads", "barbell"),
    ("Goblet Squat", "quads", "dumbbell"),
    ("Bulgarian Split Squat", "quads", "dumbbell"),
    ("Walking Lunge", "quads", "dumbbell"),
    ("Leg Press", "quads", "machine"),
    ("Hack Squat", "quads", "machine"),
    ("Leg Extension", "quads", "machine"),
    ("Bodyweight Squat", "quads", "bodyweight"),
    # Hamstrings (7)
    ("Romanian Deadlift", "hamstrings", "barbell"),
    ("Good Morning", "hamstrings", "barbell"),
    ("Dumbbell Romanian Deadlift", "hamstrings", "dumbbell"),
    ("Lying Leg Curl", "hamstrings", "machine"),
    ("Seated Leg Curl", "hamstrings", "machine"),
    ("Nordic Hamstring Curl", "hamstrings", "bodyweight"),
    ("Glute-Ham Raise", "hamstrings", "other"),
    # Glutes (6)
    ("Barbell Hip Thrust", "glutes", "barbell"),
    ("Sumo Deadlift", "glutes", "barbell"),
    ("Hip Abduction Machine", "glutes", "machine"),
    ("Cable Pull-Through", "glutes", "cable"),
    ("Cable Glute Kickback", "glutes", "cable"),
    ("Glute Bridge", "glutes", "bodyweight"),
    # Calves (4)
    ("Standing Calf Raise", "calves", "machine"),
    ("Seated Calf Raise", "calves", "machine"),
    ("Leg Press Calf Raise", "calves", "machine"),
    ("Single-Leg Dumbbell Calf Raise", "calves", "dumbbell"),
    # Core (6)
    ("Cable Crunch", "core", "cable"),
    ("Pallof Press", "core", "cable"),
    ("Hanging Leg Raise", "core", "bodyweight"),
    ("Decline Sit-Up", "core", "bodyweight"),
    ("Lying Leg Raise", "core", "bodyweight"),
    ("Ab Wheel Rollout", "core", "other"),
]


def load_builtins(apps, schema_editor):
    Exercise = apps.get_model("training", "Exercise")
    Exercise.objects.bulk_create(
        Exercise(name=name, muscle_group=muscle, equipment=equipment)
        for name, muscle, equipment in BUILTIN_EXERCISES
    )


def remove_builtins(apps, schema_editor):
    Exercise = apps.get_model("training", "Exercise")
    Exercise.objects.filter(owner__isnull=True).delete()


class Migration(migrations.Migration):
    dependencies = [
        ("training", "0001_initial"),
    ]

    operations = [
        migrations.RunPython(load_builtins, remove_builtins),
    ]
