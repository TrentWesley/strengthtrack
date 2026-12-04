"""Business rules for the training app."""

from django.db.models import Q
from django.db.models.functions import Lower

from .models import Exercise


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


def delete_or_archive_exercise(exercise):
    """Remove a custom exercise the user no longer needs.

    An exercise that no template or workout uses is deleted permanently.
    Phases 3 and 4 add the other branch: an exercise that is used is archived
    instead, so history is kept.
    """
    exercise.delete()
