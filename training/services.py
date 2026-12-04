"""Business rules for the training app."""

from django.db import IntegrityError, transaction
from django.db.models import F, Prefetch, Q
from django.db.models.functions import Lower
from django.utils import timezone

from .models import (
    Exercise,
    SessionExercise,
    SessionSet,
    TemplateExercise,
    WorkoutSession,
    WorkoutTemplate,
    plain_number,
)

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
    """True if any template or any workout (active or finished) uses it."""
    return exercise.templates.exists() or exercise.sessions.exists()


def delete_or_archive_exercise(exercise):
    """Remove a custom exercise the user no longer needs, without losing history.

    Unused: deleted permanently. In use: archived instead, so templates and
    workouts keep it unchanged; it can be restored later.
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


# ---------- workout sessions ----------


class SessionError(Exception):
    """A workout action that the rules refuse; the message is shown to the user."""


class ConfirmationNeeded(Exception):
    """The action would delete recorded work; ask the user to confirm first."""


def own_sessions(user):
    return WorkoutSession.objects.filter(user=user)


def own_active_sessions(user):
    """Sessions the active-workout endpoints may change: the user's, unfinished."""
    return own_sessions(user).filter(finished_at__isnull=True)


def active_session(user):
    return own_active_sessions(user).first()


def own_active_items(user, session_pk):
    """Exercises of the user's active session ``session_pk``."""
    return SessionExercise.objects.select_related("session", "exercise").filter(
        session__in=own_active_sessions(user), session_id=session_pk
    )


def own_active_sets(user, session_pk):
    """Sets of the user's active session ``session_pk``."""
    return SessionSet.objects.select_related("session_exercise__session").filter(
        session_exercise__session__in=own_active_sessions(user),
        session_exercise__session_id=session_pk,
    )


ACTIVE_SESSION_ERROR = "Finish or discard your current workout first."


def _create_session(user, name):
    """Create an active session, refusing if one is already active.

    The database's one-active-session constraint is the backstop for a race
    between the check and the insert.
    """
    if active_session(user):
        raise SessionError(ACTIVE_SESSION_ERROR)
    try:
        with transaction.atomic():
            return WorkoutSession.objects.create(user=user, name=name)
    except IntegrityError:
        raise SessionError(ACTIVE_SESSION_ERROR) from None


@transaction.atomic
def start_session(user, template):
    """Start a workout from a template, as an independent copy (PRD 9.2).

    Copies the name, exercises, order, and targets, and creates the planned
    number of empty, unchecked sets. The template itself is never changed.
    """
    items = list(template.items.select_related("exercise").order_by("position"))
    archived = next((i.exercise for i in items if i.exercise.is_archived), None)
    if archived:
        raise SessionError(
            f"Remove or replace {archived.name} in this template before starting."
        )
    session = _create_session(user, template.name)
    for item in items:
        session_exercise = SessionExercise.objects.create(
            session=session,
            exercise=item.exercise,
            position=item.position,
            rep_min=item.rep_min,
            rep_max=item.rep_max,
            rpe_min=item.rpe_min,
            rpe_max=item.rpe_max,
        )
        SessionSet.objects.bulk_create(
            SessionSet(session_exercise=session_exercise, position=n)
            for n in range(1, item.set_count + 1)
        )
    return session


def start_empty_session(user):
    return _create_session(user, "Workout")


def session_cards(session):
    """The session's exercises in order, each with its sets, in two queries."""
    sets = SessionSet.objects.order_by("position")
    return (
        session.items.select_related("exercise")
        .prefetch_related(Prefetch("sets", queryset=sets))
        .order_by("position")
    )


def save_set_field(session_set, field, value):
    """Autosave one validated field. A checked set must keep weight and reps."""
    if session_set.is_completed and field in ("weight", "reps") and value is None:
        raise SessionError(
            "A checked set needs weight and reps. Uncheck it to clear them."
        )
    setattr(session_set, field, value)
    session_set.save(update_fields=[field])


@transaction.atomic
def toggle_set(session_set):
    """Check a set (needs weight and reps) or uncheck it.

    Checking takes the session's next check number, so sets keep the order in
    which they were done. Unchecking keeps the entered values.
    """
    if session_set.is_completed:
        session_set.is_completed = False
        session_set.completed_order = None
    else:
        if session_set.weight is None or session_set.reps is None:
            raise SessionError("Enter weight and reps before checking this set.")
        session_id = session_set.session_exercise.session_id
        WorkoutSession.objects.filter(pk=session_id).update(
            check_counter=F("check_counter") + 1
        )
        session_set.is_completed = True
        session_set.completed_order = WorkoutSession.objects.values_list(
            "check_counter", flat=True
        ).get(pk=session_id)
    session_set.save(update_fields=["is_completed", "completed_order"])


def rename_session(session, name):
    session.name = name
    session.save(update_fields=["name"])


@transaction.atomic
def finish_session(session):
    """Finish a workout (PRD 9.2), all in one transaction.

    Needs at least one checked set. Deletes unchecked sets and exercises left
    with no sets, renumbers what remains 1..n (values and check order are kept),
    and records the finish time.
    """
    sets = SessionSet.objects.filter(session_exercise__session=session)
    if not sets.filter(is_completed=True).exists():
        raise SessionError("Check at least one set before finishing.")
    sets.filter(is_completed=False).delete()
    session.items.filter(sets__isnull=True).delete()
    renumber(session.items.order_by("position"))
    for item in session.items.all():
        renumber(item.sets.order_by("position"))
    session.finished_at = timezone.now()
    session.save(update_fields=["finished_at"])


def renumber(rows):
    """Give ordered rows contiguous positions 1..n."""
    rows = list(rows)
    for position, row in enumerate(rows, start=1):
        row.position = position
    if rows:
        type(rows[0]).objects.bulk_update(rows, ["position"])


@transaction.atomic
def add_exercise(session, exercise):
    """Add an exercise at the end of the workout with one empty set, no targets.

    Callers pass only exercises the user may newly add (``picker_exercises``).
    A duplicate is refused by name; the database constraint is the backstop.
    """
    if session.items.filter(exercise=exercise).exists():
        raise SessionError(f"{exercise.name} is already in this workout.")
    last = session.items.order_by("-position").first()
    try:
        with transaction.atomic():  # the database refuses duplicates (backstop)
            item = SessionExercise.objects.create(
                session=session,
                exercise=exercise,
                position=last.position + 1 if last else 1,
            )
    except IntegrityError as error:
        raise SessionError("This exercise can’t be added.") from error
    SessionSet.objects.create(session_exercise=item, position=1)
    return item


@transaction.atomic
def add_set(item):
    """Append an empty, unchecked set to an exercise of an active workout."""
    last = item.sets.order_by("-position").first()
    return SessionSet.objects.create(
        session_exercise=item, position=last.position + 1 if last else 1
    )


@transaction.atomic
def move_exercise(item, direction):
    """Swap an exercise with its neighbour ("up" or "down"); no-op at the ends."""
    items = list(item.session.items.order_by("position"))
    index = next(i for i, row in enumerate(items) if row.pk == item.pk)
    other = index - 1 if direction == "up" else index + 1
    if 0 <= other < len(items):
        items[index], items[other] = items[other], items[index]
        renumber(items)


@transaction.atomic
def remove_exercise(item, confirmed=False):
    """Remove an exercise and its sets (always confirmed); renumber the rest."""
    if not confirmed:
        raise ConfirmationNeeded
    session = item.session
    item.delete()
    renumber(session.items.order_by("position"))


def has_recorded_work(session_set):
    """Checked, or any value entered (weight 0 counts). Phase 8 adds videos."""
    return session_set.is_completed or any(
        value is not None
        for value in (session_set.weight, session_set.reps, session_set.rpe)
    )


@transaction.atomic
def remove_set(session_set, confirmed=False):
    """Remove one set of an active workout and renumber the rest 1..n.

    An exercise keeps at least one set. A set with recorded work is removed only
    when ``confirmed``; otherwise ConfirmationNeeded is raised and nothing
    changes. Other sets keep their values and check order, and the session's
    check counter is untouched, so check numbers are never reused.
    """
    item = session_set.session_exercise
    if item.sets.count() <= 1:
        raise SessionError(
            "An exercise keeps at least one set. Remove the exercise instead."
        )
    if has_recorded_work(session_set) and not confirmed:
        raise ConfirmationNeeded
    session_set.delete()
    renumber(item.sets.order_by("position"))


def discard_session(session):
    session.delete()
