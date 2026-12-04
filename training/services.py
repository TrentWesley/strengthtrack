"""Business rules for the training app."""

import datetime
import logging
import uuid
from decimal import ROUND_HALF_UP, Decimal
from fractions import Fraction
from pathlib import PurePath
from typing import NamedTuple

from django.db import IntegrityError, transaction
from django.db.models import Count, F, Max, OuterRef, Prefetch, Q, Subquery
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

logger = logging.getLogger(__name__)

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
    """The user's templates in their own order, with rows and exercises."""
    rows = TemplateExercise.objects.select_related("exercise").order_by("position")
    return (
        own_templates(user)
        .prefetch_related(Prefetch("items", queryset=rows))
        .order_by("position", "pk")
    )


@transaction.atomic
def move_template(template, direction):
    """Swap a template with its neighbour ("up" or "down") in the user's own
    order; no-op at the ends. Positions are renumbered 1..n."""
    templates = list(own_templates(template.user_id).order_by("position", "pk"))
    index = next(i for i, row in enumerate(templates) if row.pk == template.pk)
    other = index - 1 if direction == "up" else index + 1
    if 0 <= other < len(templates):
        templates[index], templates[other] = templates[other], templates[index]
        renumber(templates)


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
        # A new template goes last in the user's order.
        last = own_templates(user).aggregate(Max("position"))["position__max"]
        template = WorkoutTemplate(user=user, position=(last or 0) + 1)
    template.name = name
    template.save()
    template.items.all().delete()
    TemplateExercise.objects.bulk_create(
        TemplateExercise(template=template, position=position, **row)
        for position, row in enumerate(rows, start=1)
    )
    return template


# ---------- workout sessions ----------


CHECK_NEEDS_VALUES = "Enter weight and reps before checking this set."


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
    """The session's exercises in order with their sets, for the workout page.

    Each exercise gets ``previous`` (a Previous or None); each set gets
    ``previous`` (last time's text or None) and ``badges`` (provisional PR
    labels). A fixed number of queries however many exercises there are.
    """
    sets = SessionSet.objects.order_by("position")
    cards = list(
        session.items.select_related("exercise")
        .prefetch_related(Prefetch("sets", queryset=sets))
        .order_by("position")
    )
    previous = previous_performance(session.user_id, session)
    badges = pr_badges(session.user_id, session)
    for item in cards:
        item.previous = previous.get(item.exercise_id)
        for session_set in item.sets.all():
            session_set.previous = (
                item.previous.rows.get(session_set.position) if item.previous else None
            )
            session_set.badges = badges.get(session_set.pk, [])
    return cards


def estimate_for_display(value):
    """An exact estimated 1RM rounded to 0.1 lb, for display only."""
    exact = Decimal(value.numerator) / Decimal(value.denominator)
    return exact.quantize(Decimal("0.1"), rounding=ROUND_HALF_UP)


def exercise_history(user, exercise, limit=5):
    """Official records and the last ``limit`` finished workouts of an exercise.

    Only the user's own finished workouts with a checked set of it, newest first
    (ties: the later-created one first), each with its checked sets as text.
    """
    records = official_records(user, exercise)
    estimate = records.get("Est. 1RM")
    sessions = list(
        WorkoutSession.objects.filter(
            user=user,
            finished_at__isnull=False,
            items__exercise=exercise,
            items__sets__is_completed=True,
        )
        .distinct()
        .order_by("-started_at", "-pk")[:limit]
    )
    texts = {}
    for session_id, weight, reps, rpe in (
        SessionSet.objects.filter(
            is_completed=True,
            session_exercise__exercise=exercise,
            session_exercise__session__in=sessions,
        )
        .order_by("position")
        .values_list("session_exercise__session_id", "weight", "reps", "rpe")
    ):
        texts.setdefault(session_id, []).append(set_text(weight, reps, rpe))
    return {
        "heaviest": records.get("Heaviest"),
        "estimate": (
            Record(estimate_for_display(estimate.value), estimate.date)
            if estimate
            else None
        ),
        "most_reps": records.get("Most reps"),
        "rep_maxes": [(n, records.get(f"{n}RM")) for n in range(1, 13)],
        "sessions": [
            (timezone.localdate(s.started_at), s.name, texts.get(s.pk, []))
            for s in sessions
        ],
    }


class Previous(NamedTuple):
    """Last time's performance of one exercise: the workout's date, and the text
    of each checked set by set number (``{1: "225 × 5 @8"}``)."""

    date: datetime.date
    rows: dict


def set_text(weight, reps, rpe):
    """A set as ``225 × 5 @8``; the ``@`` part only when RPE was recorded."""
    text = f"{plain_number(weight)} × {reps}"
    return f"{text} @{plain_number(rpe)}" if rpe is not None else text


def previous_performance(user, session):
    """{exercise_id: Previous} for the exercises of ``session`` (PRD 9.3).

    For each exercise separately: the user's most recent finished workout (by
    start time, ties broken by the later-created one), other than ``session``,
    with at least one checked set of it. Only that workout's checked sets are
    used. Two queries however many exercises the session has.
    """
    latest = (
        WorkoutSession.objects.filter(
            user=user,
            finished_at__isnull=False,
            items__exercise=OuterRef("exercise"),
            items__sets__is_completed=True,
        )
        .exclude(pk=session.pk)
        .order_by("-started_at", "-pk")
        .values("pk")[:1]
    )
    pairs = [
        (exercise_id, previous_id)
        for exercise_id, previous_id in session.items.annotate(
            previous_id=Subquery(latest)
        ).values_list("exercise_id", "previous_id")
        if previous_id
    ]
    if not pairs:
        return {}
    match = Q()
    for exercise_id, previous_id in pairs:
        match |= Q(
            session_exercise__exercise_id=exercise_id,
            session_exercise__session_id=previous_id,
        )
    rows = SessionSet.objects.filter(match, is_completed=True).values_list(
        "session_exercise__exercise_id",
        "session_exercise__session__started_at",
        "position",
        "weight",
        "reps",
        "rpe",
    )
    result = {}
    for exercise_id, started_at, position, weight, reps, rpe in rows:
        previous = result.setdefault(
            exercise_id, Previous(timezone.localdate(started_at), {})
        )
        previous.rows[position] = set_text(weight, reps, rpe)
    return result


class Record(NamedTuple):
    """A personal record: its value and the date it was first reached."""

    value: object
    date: datetime.date


def set_record_values(weight, reps):
    """The record values one checked set can claim (PRD 9.4), by label.

    Weight 0 counts only for most reps. Exact-rep records cover 1–12 reps. The
    estimated 1RM is the weight for a single, Epley for 2–10 reps (none above
    10), kept as an exact Fraction so equal results compare equal; round only
    for display. RPE is never considered.
    """
    values = {}
    if weight > 0:
        values["Heaviest"] = weight
        if reps <= 12:
            values[f"{reps}RM"] = weight
        if reps == 1:
            values["Est. 1RM"] = Fraction(weight)
        elif reps <= 10:
            values["Est. 1RM"] = Fraction(weight) * (30 + reps) / 30
    values["Most reps"] = reps
    return values


def apply_set(records, weight, reps, date):
    """Update ``records`` with one set; return the labels it strictly beat or set.

    Ties change nothing, so a record keeps the date it was first reached.
    """
    improved = []
    for label, value in set_record_values(weight, reps).items():
        current = records.get(label)
        if current is None or value > current.value:
            records[label] = Record(value, date)
            improved.append(label)
    return improved


def records_by_exercise(user, exercise_ids, exclude_session=None):
    """{exercise_id: {label: Record}} from the user's checked sets in finished
    workouts (PRD 9.4), in one query.

    Computed on every call, never stored, so edits and deletions show at once.
    Sets are read in the order they were done, so ties keep the earliest date.
    """
    rows = SessionSet.objects.filter(
        is_completed=True,
        session_exercise__exercise_id__in=exercise_ids,
        session_exercise__session__user=user,
        session_exercise__session__finished_at__isnull=False,
    )
    if exclude_session is not None:
        rows = rows.exclude(session_exercise__session=exclude_session)
    rows = rows.order_by(
        "session_exercise__session__started_at",
        "session_exercise__session_id",
        "completed_order",
    ).values_list(
        "session_exercise__exercise_id",
        "weight",
        "reps",
        "session_exercise__session__started_at",
    )
    result = {}
    for exercise_id, weight, reps, started_at in rows:
        records = result.setdefault(exercise_id, {})
        apply_set(records, weight, reps, timezone.localdate(started_at))
    return result


def official_records(user, exercise):
    """{label: Record} for one exercise (PRD 9.4)."""
    return records_by_exercise(user, [exercise.pk]).get(exercise.pk, {})


def pr_badges(user, session):
    """{set_pk: [record labels]} for the session's provisional PRs (PRD 9.5).

    Per exercise: start from a copy of the official records (finished workouts
    only), then apply this session's checked sets in check order; a set gets the
    labels it strictly beats or establishes. Official records are not changed.
    Two queries however many exercises the session has.
    """
    official = records_by_exercise(
        user, session.items.values("exercise_id"), exclude_session=session
    )
    badges = {}
    today = timezone.localdate(session.started_at)
    checked = (
        SessionSet.objects.filter(session_exercise__session=session, is_completed=True)
        .order_by("completed_order")
        .values_list("pk", "session_exercise__exercise_id", "weight", "reps")
    )
    running = {}
    for pk, exercise_id, weight, reps in checked:
        if exercise_id not in running:
            running[exercise_id] = dict(official.get(exercise_id, {}))
        improved = apply_set(running[exercise_id], weight, reps, today)
        if improved:
            badges[pk] = improved
    return badges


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
            raise SessionError(CHECK_NEEDS_VALUES)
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
    """Checked, any value entered (weight 0 counts), or a video attached."""
    return (
        session_set.is_completed
        or bool(session_set.video)
        or any(
            value is not None
            for value in (session_set.weight, session_set.reps, session_set.rpe)
        )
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


# ---------- completed workouts: history and edit mode ----------


class UnknownRow(Exception):
    """A submitted exercise or set doesn't belong to the workout being edited."""


def own_finished_sessions(user):
    return own_sessions(user).filter(finished_at__isnull=False)


def history_exercises(user):
    """Exercises for the history filter: those in the user's finished workouts
    (built-ins and the user's own only), by name."""
    return (
        visible_exercises(user)
        .filter(sessions__in=own_finished_sessions(user))
        .distinct()
        .order_by(Lower("name"), "pk")
    )


def history_sessions(user, q="", sort="newest", exercise=None):
    """The user's finished workouts for the History tab (PRD stories 36–38),
    with ``exercise_count`` and ``set_count`` (checked sets) for the cards.

    The exercise filter uses the session–exercise many-to-many field, in a
    subquery so it can't narrow the counts. Ties in start time go by id.
    """
    sessions = own_finished_sessions(user)
    if q:
        sessions = sessions.filter(name__icontains=q)
    if exercise is not None:
        with_exercise = WorkoutSession.objects.filter(exercises=exercise)
        sessions = sessions.filter(pk__in=with_exercise.values("pk"))
    order = ("started_at", "pk") if sort == "oldest" else ("-started_at", "-pk")
    return sessions.annotate(
        exercise_count=Count("items", distinct=True),
        set_count=Count("items__sets", filter=Q(items__sets__is_completed=True)),
        video_count=Count("items__sets", filter=~Q(items__sets__video="")),
    ).order_by(*order)


@transaction.atomic
def delete_completed_workout(session):
    """Delete a finished workout with its exercise rows and sets (PRD story 41).
    Exercises and templates are untouched; records and previous performance
    are computed from stored sets, so they update by themselves."""
    session.delete()


def workout_edit_rows(session):
    """Edit-mode rows for a completed workout: one dict per exercise, in order,
    each with its sets. Nothing here is saved; Save Changes does that."""
    return [
        {
            "id": item.pk,
            "exercise": item.exercise_id,
            "remove": False,
            "sets": [
                {
                    "id": s.pk,
                    "weight": plain_number(s.weight),
                    "reps": s.reps,
                    "rpe": plain_number(s.rpe),
                    "done": s.is_completed,
                    "remove": False,
                    "remove_video": False,
                }
                for s in item.sets.all()
            ],
        }
        for item in session.items.prefetch_related(
            Prefetch("sets", queryset=SessionSet.objects.order_by("position"))
        ).order_by("position")
    ]


def blank_edit_set():
    return {
        "id": None,
        "weight": None,
        "reps": None,
        "rpe": None,
        "done": False,
        "remove": False,
        "remove_video": False,
    }


def flatten_edit_rows(rows):
    """Formset initial data: exercise rows, and set rows that name their
    exercise row by index (``ex``)."""
    exercises, sets = [], []
    for index, row in enumerate(rows):
        exercises.append({k: row[k] for k in ("id", "exercise", "remove")})
        sets.extend({**s, "ex": index} for s in row["sets"])
    return exercises, sets


def nest_edit_rows(exercises, sets):
    """The reverse of flatten_edit_rows; a set naming no exercise row is an error."""
    rows = [{**row, "sets": []} for row in exercises]
    for s in sets:
        index = s.get("ex")
        if not isinstance(index, int) or not 0 <= index < len(rows):
            raise UnknownRow
        rows[index]["sets"].append({k: v for k, v in s.items() if k != "ex"})
    return rows


def apply_edit_action(rows, action, addable_exercises):
    """Edit-mode rows after an unsaved action: add:<exercise id> (one empty set),
    addset:<row>, up:<row>, down:<row>. Typed values and removal marks are kept."""
    verb, _, arg = action.partition(":")
    rows = list(rows)
    if verb == "add":
        already = {str(row["exercise"]) for row in rows}
        exercise = addable_exercises.filter(pk=arg).first() if arg.isdigit() else None
        if exercise and str(exercise.pk) not in already:
            rows.append(
                {
                    "id": None,
                    "exercise": exercise.pk,
                    "remove": False,
                    "sets": [blank_edit_set()],
                }
            )
        return rows
    if not arg.isdigit() or int(arg) >= len(rows):
        return rows
    i = int(arg)
    if verb == "addset":
        rows[i] = {**rows[i], "sets": [*rows[i]["sets"], blank_edit_set()]}
    elif verb == "up" and i > 0:
        rows[i - 1], rows[i] = rows[i], rows[i - 1]
    elif verb == "down" and i < len(rows) - 1:
        rows[i], rows[i + 1] = rows[i + 1], rows[i]
    return rows


def check_edit_rows(user, rows, items, sets):
    """Validate the edit form's rows before anything is written.

    Raises UnknownRow (a 404) for ids that aren't this workout's, are repeated,
    or don't match their exercise row, and SessionError for an exercise that
    can't be added, a duplicate exercise, or no checked set left.
    """
    seen_items, seen_sets, seen_exercises = set(), set(), set()
    for row in rows:
        if row["id"] is not None:
            item = items.get(row["id"])
            if item is None or row["id"] in seen_items:
                raise UnknownRow
            if item.exercise_id != row["exercise"]:
                raise UnknownRow
            seen_items.add(row["id"])
        for data in row["sets"]:
            if data["id"] is None:
                continue
            stored = sets.get(data["id"])
            if stored is None or data["id"] in seen_sets:
                raise UnknownRow
            if row["id"] is None or stored.session_exercise_id != row["id"]:
                raise UnknownRow
            seen_sets.add(data["id"])

    new_ids = [row["exercise"] for row in rows if row["id"] is None]
    addable = picker_exercises(user).in_bulk(new_ids)
    names = dict(
        Exercise.objects.filter(pk__in=[r["exercise"] for r in rows]).values_list(
            "pk", "name"
        )
    )
    for row in rows:  # addable first, so only allowed names are ever shown
        if row["id"] is None and row["exercise"] not in addable:
            raise SessionError("This exercise can’t be added.")
        if row["exercise"] in seen_exercises:
            raise SessionError(f"{names[row['exercise']]} is already in this workout.")
        seen_exercises.add(row["exercise"])

    if not any(
        s["done"] and not s["remove"]
        for row in rows
        if not row["remove"]
        for s in row["sets"]
    ):
        raise SessionError("No checked sets would remain. Delete the workout instead.")


@transaction.atomic
def save_completed_workout(user, session, name, rows):
    """Save Changes (PRD story 40): apply the edit form in one transaction.

    ``rows`` are the cleaned exercise rows in display order, each with its sets.
    Kept: rows not marked for removal, and their sets that are checked and not
    marked. Everything else in the workout is deleted, as are exercises left
    without sets. Kept rows are updated in place and renumbered 1..n. Stored
    sets keep their check order; newly checked sets get the next numbers in
    display order. The start and finish times are never changed.
    """
    items = {item.pk: item for item in session.items.all()}
    sets = {
        s.pk: s for s in SessionSet.objects.filter(session_exercise__session=session)
    }
    check_edit_rows(user, rows, items, sets)

    kept_items, kept_sets = [], []  # kept_sets: (item, set) in display order
    for row in rows:
        if row["remove"]:
            continue
        row_sets = [s for s in row["sets"] if s["done"] and not s["remove"]]
        if not row_sets:
            continue
        if row["id"] is None:
            item = SessionExercise(session=session, exercise_id=row["exercise"])
        else:
            item = items[row["id"]]
        kept_items.append(item)
        for data in row_sets:
            session_set = sets[data["id"]] if data["id"] else SessionSet()
            if data.get("remove_video") and session_set.video:
                delete_video_file_on_commit(session_set.video.name)
                session_set.video = ""
            session_set.weight = data["weight"]
            session_set.reps = data["reps"]
            session_set.rpe = data["rpe"]
            kept_sets.append((item, session_set))

    kept_set_pks = {s.pk for _, s in kept_sets if s.pk}
    SessionSet.objects.filter(pk__in=set(sets) - kept_set_pks).delete()
    kept_item_pks = {item.pk for item in kept_items if item.pk}
    session.items.exclude(pk__in=kept_item_pks).delete()

    for position, item in enumerate(kept_items, start=1):
        item.position = position
        item.save()
    counter = session.check_counter
    positions = {}
    for item, session_set in kept_sets:
        positions[item.pk] = positions.get(item.pk, 0) + 1
        session_set.session_exercise = item
        session_set.position = positions[item.pk]
        session_set.is_completed = True
        if session_set.completed_order is None:
            counter += 1
            session_set.completed_order = counter
        session_set.save()

    session.name = name
    session.check_counter = counter
    session.save(update_fields=["name", "check_counter"])
    return session


# ---------- private set videos ----------


def own_set(user, session_pk, set_pk):
    """One of the user's sets, in session ``session_pk`` (active or finished)."""
    return SessionSet.objects.select_related("session_exercise__session").get(
        pk=set_pk,
        session_exercise__session_id=session_pk,
        session_exercise__session__user=user,
    )


def video_storage():
    return SessionSet._meta.get_field("video").storage


def delete_video_file_on_commit(name):
    """Delete a stored video once the current transaction commits (at once if
    there is none). A rolled-back transaction keeps the file.

    The database change has already committed when this runs, so a failure to
    delete the file is logged, never raised: the response must not suggest the
    change was undone. At worst an unreferenced file is left on disk.
    """
    if name:
        transaction.on_commit(lambda: _delete_video_file(name), robust=True)


def _delete_video_file(name):
    try:
        video_storage().delete(name)
    except OSError:
        logger.exception("Could not delete video file %s", name)


VIDEO_CHANGED_ERROR = "This video was changed in the meantime. Please try again."
COMPLETED_REMOVE_ERROR = "To remove this video, use Edit on the workout."
COMPLETED_REPLACE_ERROR = (
    "To replace this video, remove it in edit mode and save, then attach a new one."
)


@transaction.atomic
def remove_video(session_set):
    """Remove a set's video in an active workout (PRD story 44).

    Only clears the video this request saw, and only while the workout is
    active (completed workouts use edit mode); the file goes after commit.
    """
    name = session_set.video.name
    if session_set.session_exercise.session.finished_at is not None:
        raise SessionError(COMPLETED_REMOVE_ERROR)
    still_current = SessionSet.objects.filter(
        pk=session_set.pk,
        video=name,
        session_exercise__session__finished_at__isnull=True,
    )
    if not name or not still_current.update(video=""):
        raise SessionError(VIDEO_CHANGED_ERROR)
    delete_video_file_on_commit(name)
    session_set.video.name = ""


def attach_video(session_set, upload):
    """Attach a video to a set, or replace it in an active workout (PRD 42, 44).

    The file is written first under a random name; the row is then switched
    to it only if the set still holds the video this request started from
    and, for a completed workout, still has none. Otherwise, or if the update
    fails, the new file is deleted and nothing changes. A replaced file is
    deleted only after commit.
    """
    old = session_set.video.name
    if old and session_set.session_exercise.session.finished_at is not None:
        raise SessionError(COMPLETED_REPLACE_ERROR)
    extension = PurePath(upload.name).suffix.lower()
    upload.seek(0)
    name = video_storage().save(f"videos/{uuid.uuid4().hex}{extension}", upload)
    try:
        with transaction.atomic():
            unchanged = SessionSet.objects.filter(pk=session_set.pk, video=old)
            if old:  # replacing is for active workouts only
                unchanged = unchanged.filter(
                    session_exercise__session__finished_at__isnull=True
                )
            if not unchanged.update(video=name):
                raise SessionError(VIDEO_CHANGED_ERROR)
            delete_video_file_on_commit(old)
    except BaseException:
        video_storage().delete(name)
        raise
    session_set.video.name = name
    return session_set
