"""Business rules for the training app."""

from django.db import transaction
from django.db.models import Prefetch, Q
from django.db.models.functions import Lower

from .models import Exercise, TemplateExercise, WorkoutTemplate

TEMPLATE_ROW_FIELDS = (
    "exercise",
    "set_count",
    "rep_min",
    "rep_max",
    "rpe_min",
    "rpe_max",
)


def visible_exercises(user):
    """Exercises ``user`` may see: built-ins plus their own custom exercises."""
    return Exercise.objects.filter(Q(owner__isnull=True) | Q(owner=user))


def own_exercises(user):
    """Exercises ``user`` may change: only their own custom exercises."""
    return Exercise.objects.filter(owner=user)


def library_exercises(
    user, *, q="", muscle="", equipment="", sort="az", archived=False
):
    """The exercise library for ``user``, searched, filtered, and sorted.

    Without ``archived``: active built-in and custom exercises.
    With ``archived``: only the user's own archived exercises.
    """
    if archived:
        exercises = own_exercises(user).filter(is_archived=True)
    else:
        exercises = visible_exercises(user).filter(is_archived=False)
    if q:
        exercises = exercises.filter(name__icontains=q)
    if muscle:
        exercises = exercises.filter(muscle_group=muscle)
    if equipment:
        exercises = exercises.filter(equipment=equipment)
    name_order = Lower("name").desc() if sort == "za" else Lower("name").asc()
    return exercises.order_by(name_order, "pk")


def restore_exercise(exercise):
    exercise.is_archived = False
    exercise.save(update_fields=["is_archived"])


def exercise_is_in_use(exercise):
    """True if a template uses the exercise. (Phase 4 adds workouts.)"""
    return exercise.templates.exists()


def delete_or_archive_exercise(exercise):
    """Remove a custom exercise the user no longer needs, without losing history.

    Unused: deleted permanently. In use: archived instead, so templates keep it
    unchanged (same row, position, and targets); it can be restored later.
    Returns "deleted" or "archived".
    """
    if exercise_is_in_use(exercise):
        exercise.is_archived = True
        exercise.save(update_fields=["is_archived"])
        return "archived"
    exercise.delete()
    return "deleted"


# ---------- workout templates ----------


def own_templates(user):
    return WorkoutTemplate.objects.filter(user=user)


def template_row_exercises(user, template):
    """Exercises a template row may hold: the user's visible active exercises,
    plus any already in this template (so an exercise archived later doesn't
    lock the template). Newly added rows must be active."""
    allowed = Q(is_archived=False)
    if template is not None:
        allowed |= Q(pk__in=template.items.values("exercise"))
    return visible_exercises(user).filter(allowed)


def picker_exercises(user):
    """Exercises that can be newly added: visible and not archived."""
    return visible_exercises(user).filter(is_archived=False)


def user_templates(user):
    """The user's templates, sorted by name, with their rows and exercises."""
    rows = TemplateExercise.objects.select_related("exercise").order_by("position")
    return (
        own_templates(user)
        .prefetch_related(Prefetch("items", queryset=rows))
        .order_by(Lower("name"), "pk")
    )


def plain_number(value):
    """Show a stored decimal as typed: 8.0 -> "8", 7.5 -> "7.5"."""
    if value is None:
        return None
    return str(value.quantize(1)) if value == value.to_integral() else str(value)


def template_rows(template):
    """Editor rows (one dict per exercise) for an existing template."""
    return [
        {
            "exercise": item.exercise_id,
            "set_count": item.set_count,
            "rep_min": item.rep_min,
            "rep_max": item.rep_max,
            "rpe_min": plain_number(item.rpe_min),
            "rpe_max": plain_number(item.rpe_max),
        }
        for item in template.items.order_by("position")
    ]


def apply_editor_action(rows, action, addable_exercises):
    """Return the editor rows after an unsaved add/up/down/remove action.

    Rows keep whatever values were typed, so nothing entered is lost. Nothing is
    saved here; Save template does that.
    """
    verb, _, arg = action.partition(":")
    rows = list(rows)
    if verb == "add":
        already = {str(row["exercise"]) for row in rows}
        exercise = addable_exercises.filter(pk=arg).first() if arg.isdigit() else None
        if exercise and str(exercise.pk) not in already:
            rows.append({"exercise": exercise.pk, "set_count": 3})
        return rows
    if not arg.isdigit() or int(arg) >= len(rows):
        return rows
    i = int(arg)
    if verb == "remove":
        del rows[i]
    elif verb == "up" and i > 0:
        rows[i - 1], rows[i] = rows[i], rows[i - 1]
    elif verb == "down" and i < len(rows) - 1:
        rows[i], rows[i + 1] = rows[i + 1], rows[i]
    return rows


@transaction.atomic
def save_template(user, template, name, rows):
    """Create or update a template and its rows in one transaction.

    ``rows`` are cleaned editor rows in display order; positions are renumbered
    1, 2, 3, ... from that order.
    """
    if template is None:
        template = WorkoutTemplate(user=user)
    template.name = name
    template.save()
    template.items.all().delete()
    TemplateExercise.objects.bulk_create(
        TemplateExercise(template=template, position=position, **row)
        for position, row in enumerate(rows, start=1)
    )
    return template
