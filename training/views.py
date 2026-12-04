import re
from pathlib import PurePath

from django.contrib import messages
from django.core.paginator import Paginator
from django.db.models.functions import Lower
from django.http import FileResponse, Http404, HttpResponse, StreamingHttpResponse
from django.shortcuts import get_object_or_404, redirect, render
from django.urls import reverse
from django.utils.cache import patch_vary_headers
from django.views.decorators.http import require_GET, require_POST

from . import services
from .forms import (
    AddExerciseForm,
    EditExerciseFormSet,
    EditSetFormSet,
    ExerciseForm,
    HistoryFilterForm,
    LibraryFilterForm,
    MoveExerciseForm,
    SetFieldForm,
    TemplateNameForm,
    TemplateRowFormSet,
    VideoForm,
    WorkoutNameForm,
)
from .models import SessionSet

LIBRARY_PAGE_SIZE = 25
HISTORY_PAGE_SIZE = 20


def is_htmx_partial(request):
    """An htmx request that wants a fragment (not a history restore)."""
    return (
        "HX-Request" in request.headers
        and "HX-History-Restore-Request" not in request.headers
    )


def workout(request):
    """The Workout tab opens the active workout directly; ?list shows templates."""
    active = services.active_session(request.user)
    if active and "list" not in request.GET:
        return redirect("training:session-detail", pk=active.pk)
    context = {
        "tab": "workout",
        "templates": services.user_templates(request.user),
        "active": active,
    }
    return render(request, "training/workout.html", context)


def history(request):
    exercises = services.history_exercises(request.user)
    filter_form = HistoryFilterForm(request.GET, exercises=exercises)
    filters = filter_form.filters()
    sessions = services.history_sessions(request.user, **filters)
    page = Paginator(sessions, HISTORY_PAGE_SIZE).get_page(request.GET.get("page"))
    context = {
        "tab": "history",
        "filter_form": filter_form,
        "filters": filters,
        "exercises": exercises,
        "page": page,
    }
    template = "training/history.html"
    if is_htmx_partial(request):
        template += "#results"
    response = render(request, template, context)
    patch_vary_headers(response, ["HX-Request"])
    return response


def exercises(request):
    filter_form = LibraryFilterForm(request.GET)
    filters = filter_form.filters()
    exercise_list = services.library_exercises(request.user, **filters)
    page = Paginator(exercise_list, LIBRARY_PAGE_SIZE).get_page(request.GET.get("page"))
    context = {
        "tab": "exercises",
        "filter_form": filter_form,
        "filters": filters,
        "page": page,
    }
    template = "training/exercises.html"
    if is_htmx_partial(request):
        template += "#results"
    response = render(request, template, context)
    patch_vary_headers(response, ["HX-Request"])
    return response


def exercise_detail(request, pk):
    exercise = get_object_or_404(services.visible_exercises(request.user), pk=pk)
    context = {
        "tab": "exercises",
        "exercise": exercise,
        "history": services.exercise_history(request.user, exercise),
        "will_archive": not exercise.is_builtin
        and services.exercise_is_in_use(exercise),
    }
    return render(request, "training/exercise_detail.html", context)


@require_GET
def exercise_history(request, pk):
    """Records and the last 5 workouts of an exercise, for the workout's sheet."""
    exercise = get_object_or_404(services.visible_exercises(request.user), pk=pk)
    context = {
        "exercise": exercise,
        "history": services.exercise_history(request.user, exercise),
    }
    return render(request, "training/partials/exercise_history.html", context)


def exercise_create(request):
    form = ExerciseForm(request.POST or None, owner=request.user)
    if request.method == "POST" and form.is_valid():
        exercise = form.save()
        messages.success(request, f"Created “{exercise.name}”.")
        return redirect("training:exercise-detail", pk=exercise.pk)
    return render(
        request, "training/exercise_form.html", {"tab": "exercises", "form": form}
    )


def exercise_edit(request, pk):
    exercise = get_object_or_404(services.own_exercises(request.user), pk=pk)
    form = ExerciseForm(request.POST or None, instance=exercise, owner=request.user)
    if request.method == "POST" and form.is_valid():
        form.save()
        messages.success(request, "Exercise saved.")
        return redirect("training:exercise-detail", pk=exercise.pk)
    context = {"tab": "exercises", "form": form, "exercise": exercise}
    return render(request, "training/exercise_form.html", context)


@require_POST
def exercise_delete(request, pk):
    exercise = get_object_or_404(services.own_exercises(request.user), pk=pk)
    if services.delete_or_archive_exercise(exercise) == "archived":
        messages.success(
            request,
            f"Archived “{exercise.name}”. It’s used in a template, so it was kept. "
            "Restore it from Show archived.",
        )
    else:
        messages.success(request, f"Deleted “{exercise.name}”.")
    return redirect("training:exercises")


@require_POST
def exercise_restore(request, pk):
    exercise = get_object_or_404(services.own_exercises(request.user), pk=pk)
    services.restore_exercise(exercise)
    messages.success(request, f"Restored “{exercise.name}”.")
    return redirect("training:exercise-detail", pk=exercise.pk)


# ---------- workout templates ----------


def template_create(request):
    return template_editor(request, None)


def template_edit(request, pk):
    template = get_object_or_404(services.own_templates(request.user), pk=pk)
    return template_editor(request, template)


@require_POST
def template_delete(request, pk):
    template = get_object_or_404(services.own_templates(request.user), pk=pk)
    template.delete()
    messages.success(request, f"Deleted template “{template.name}”.")
    return redirect("training:workout")


@require_POST
def template_move(request, pk):
    """Move a template up or down on the Workout tab (the three-dot menu)."""
    template = get_object_or_404(services.own_templates(request.user), pk=pk)
    form = MoveExerciseForm(request.POST)
    if form.is_valid():
        services.move_template(template, form.cleaned_data["direction"])
    else:
        messages.error(request, "Choose up or down.")
    return redirect("training:workout")


def template_editor(request, template):
    """The single-form template editor.

    - GET with ``picker``: the exercise picker results (htmx).
    - POST with ``action``: an unsaved add/up/down/remove; returns the rows (htmx).
    - POST without ``action``: Save template (validates and saves atomically).
    """
    exercises = services.template_row_exercises(request.user, template)
    picker_exercises = services.picker_exercises(request.user)
    formset_kwargs = {"prefix": "rows", "form_kwargs": {"exercises": exercises}}
    context = {"tab": "workout", "template": template, "editor_url": request.path}

    if request.method == "GET" and "picker" in request.GET:
        return exercise_picker(request, picker_exercises, context)

    if request.method == "POST":
        name_form = TemplateNameForm(request.POST)
        formset = TemplateRowFormSet(request.POST, **formset_kwargs)
        action = request.POST.get("action", "")
        if action:
            allowed = {str(pk) for pk in exercises.values_list("pk", flat=True)}
            rows = [
                {name: form[name].value() for name in services.TEMPLATE_ROW_FIELDS}
                for form in formset.forms
                if str(form["exercise"].value()) in allowed  # drop crafted rows
            ]
            rows = services.apply_editor_action(rows, action, picker_exercises)
            formset = TemplateRowFormSet(initial=rows, **formset_kwargs)
            context["formset"] = with_exercises(formset, exercises)
            return render(request, "training/template_form.html#rows", context)
        if name_form.is_valid() and formset.is_valid():
            rows = [form.cleaned_data for form in formset.forms]
            saved = services.save_template(
                request.user, template, name_form.cleaned_data["name"], rows
            )
            messages.success(request, f"Saved template “{saved.name}”.")
            return redirect("training:workout")
    else:
        name_form = TemplateNameForm(
            initial={"name": template.name if template else ""}
        )
        rows = services.template_rows(template) if template else []
        formset = TemplateRowFormSet(initial=rows, **formset_kwargs)

    context |= {"name_form": name_form, "formset": with_exercises(formset, exercises)}
    return render(request, "training/template_form.html", context)


def with_exercises(formset, exercises):
    """Attach each row's Exercise (for its name and archived mark) in one query."""
    ids = [form["exercise"].value() for form in formset.forms]
    by_id = {str(e.pk): e for e in exercises.filter(pk__in=[i for i in ids if i])}
    for form, exercise_id in zip(formset.forms, ids, strict=True):
        form.exercise_obj = by_id.get(str(exercise_id))
    return formset


def exercise_picker(request, picker_exercises, context):
    """Picker results: search by name, mark exercises already in the editor."""
    added = {
        int(value)
        for key, value in request.GET.items()
        if key.endswith("-exercise") and value.isdigit()
    }
    q = request.GET.get("q", "").strip()[:100]
    results = picker_exercises.filter(name__icontains=q) if q else picker_exercises
    context |= {
        "results": results.order_by(Lower("name"), "pk"),
        "added": added,
    }
    return render(request, "training/template_form.html#picker", context)


# ---------- workout sessions ----------


@require_POST
def session_start(request, template_pk):
    template = get_object_or_404(services.own_templates(request.user), pk=template_pk)
    try:
        session = services.start_session(request.user, template)
    except services.SessionError as error:
        messages.error(request, str(error))
        return redirect(f"{reverse('training:workout')}?list")
    return redirect("training:session-detail", pk=session.pk)


@require_POST
def session_start_empty(request):
    try:
        session = services.start_empty_session(request.user)
    except services.SessionError as error:
        messages.error(request, str(error))
        return redirect(f"{reverse('training:workout')}?list")
    return redirect("training:session-detail", pk=session.pk)


def session_detail(request, pk):
    session = get_object_or_404(services.own_sessions(request.user), pk=pk)
    if not session.is_active:
        return redirect("training:history-detail", pk=session.pk)
    context = {
        "tab": "workout",
        "session": session,
        "cards": services.session_cards(session),
    }
    return render(request, "training/session.html", context)


def active_set(request, session_pk, set_pk):
    """A set of the user's own active workout; anything else is 404."""
    return get_object_or_404(
        services.own_active_sets(request.user, session_pk), pk=set_pk
    )


@require_POST
def set_update(request, session_pk, set_pk):
    """Autosave one field of a set. Invalid values: 422, stored value kept."""
    session_set = active_set(request, session_pk, set_pk)
    field = next((f for f in ("weight", "reps", "rpe") if f in request.POST), None)
    form = SetFieldForm(request.POST)
    if field is None or not form.is_valid():
        errors = form.errors.get(field, ["Not saved."]) if field else ["Not saved."]
        return render(
            request,
            "training/session.html#autosave",
            {"errors": errors, "saved": False},
            status=422,
        )
    try:
        services.save_set_field(session_set, field, form.cleaned_data[field])
    except services.SessionError as error:
        return render(
            request,
            "training/session.html#autosave",
            {"errors": [str(error)], "saved": False},
            status=422,
        )
    # Badges may change; they are updated out of band, and no input is replaced.
    card = card_of(session_set)
    return render(
        request, "training/session.html#autosave", {"saved": True, "item": card}
    )


@require_POST
def set_check(request, session_pk, set_pk):
    """Check or uncheck a set; re-render just that row."""
    session_set = active_set(request, session_pk, set_pk)
    status, errors = 200, []
    try:
        services.toggle_set(session_set)
    except services.SessionError as error:
        status, errors = 422, [str(error)]
    card = card_of(session_set)
    sets = list(card.sets.all())
    context = {
        "session": session_set.session_exercise.session,
        "item": card,
        "set": next(s for s in sets if s.pk == session_set.pk),
        "set_count": len(sets),
        "row_errors": errors,
    }
    return render(
        request, "training/session.html#check_response", context, status=status
    )


def card_of(session_set):
    """The set's exercise card, with previous performance and badges."""
    item = session_set.session_exercise
    cards = services.session_cards(item.session)
    return next(card for card in cards if card.pk == item.pk)


def session_exercise_picker(request, pk):
    """Picker results for the active workout; exercises already in it are marked."""
    session = get_object_or_404(services.own_active_sessions(request.user), pk=pk)
    q = request.GET.get("q", "").strip()[:100]
    results = services.picker_exercises(request.user)
    if q:
        results = results.filter(name__icontains=q)
    context = {
        "session": session,
        "results": results.order_by(Lower("name"), "pk"),
        "added": set(session.items.values_list("exercise_id", flat=True)),
    }
    return render(request, "training/session.html#picker", context)


@require_POST
def session_exercise_add(request, pk):
    """Add the picked exercise; re-render the exercise cards."""
    session = get_object_or_404(services.own_active_sessions(request.user), pk=pk)
    form = AddExerciseForm(
        request.POST, exercises=services.picker_exercises(request.user)
    )
    if not form.is_valid():  # unknown, blank, malformed, archived, or not yours
        raise Http404
    try:
        services.add_exercise(session, form.cleaned_data["exercise"])
    except services.SessionError as error:
        return render_cards(request, session, status=422, list_errors=[str(error)])
    return render_cards(request, session)


def active_item(request, session_pk, item_pk):
    """An exercise of the user's own active workout; anything else is 404."""
    return get_object_or_404(
        services.own_active_items(request.user, session_pk), pk=item_pk
    )


def render_card(request, item, status=200, **extra):
    cards = services.session_cards(item.session)
    context = {
        "session": item.session,
        "item": next(card for card in cards if card.pk == item.pk),
        "last_position": len(cards),
    } | extra
    return render(
        request, "training/session.html#exercise_card", context, status=status
    )


def render_cards(request, session, status=200, **extra):
    context = {"session": session, "cards": services.session_cards(session)} | extra
    return render(request, "training/session.html#cards", context, status=status)


def confirm_dialog(request, session, title, text, action, target):
    """A confirmation dialog, sent to the page's dialog slot instead of the target."""
    response = render(
        request,
        "training/session.html#remove_dialog",
        {
            "session": session,
            "title": title,
            "text": text,
            "action": action,
            "target": target,
        },
    )
    response["HX-Retarget"] = "#dialog-slot"
    response["HX-Reswap"] = "innerHTML"
    return response


@require_POST
def session_set_add(request, session_pk, item_pk):
    item = active_item(request, session_pk, item_pk)
    services.add_set(item)
    return render_card(request, item)


@require_POST
def session_exercise_move(request, session_pk, item_pk):
    item = active_item(request, session_pk, item_pk)
    form = MoveExerciseForm(request.POST)
    if not form.is_valid():
        return render_cards(
            request, item.session, status=422, list_errors=["Choose up or down."]
        )
    services.move_exercise(item, form.cleaned_data["direction"])
    return render_cards(request, item.session)


@require_POST
def session_exercise_remove(request, session_pk, item_pk):
    item = active_item(request, session_pk, item_pk)
    try:
        services.remove_exercise(item, confirmed="confirmed" in request.POST)
    except services.ConfirmationNeeded:
        return confirm_dialog(
            request,
            item.session,
            f"Remove {item.exercise.name}?",
            "This exercise and all its sets will be removed from this workout.",
            request.path,
            "#session-cards",
        )
    return render_cards(request, item.session)


@require_POST
def set_remove(request, session_pk, set_pk):
    """Remove one set (Edit layout ✕); re-render its exercise card.

    If the set holds recorded work and the request isn't confirmed, nothing is
    deleted and a confirmation dialog is returned instead.
    """
    session_set = active_set(request, session_pk, set_pk)
    item = session_set.session_exercise
    try:
        services.remove_set(session_set, confirmed="confirmed" in request.POST)
    except services.ConfirmationNeeded:
        return confirm_dialog(
            request,
            item.session,
            "Remove set?",
            f"Set {session_set.position} has recorded values or a video. "
            "Removing it deletes them.",
            request.path,
            f"#card-{item.pk}",
        )
    except services.SessionError as error:
        return render_card(request, item, status=422, card_errors=[str(error)])
    return render_card(request, item)


@require_POST
def session_rename(request, pk):
    session = get_object_or_404(services.own_active_sessions(request.user), pk=pk)
    form = WorkoutNameForm(request.POST)
    if not form.is_valid():
        return render(
            request,
            "training/session.html#autosave",
            {
                "errors": ["Give the workout a name (up to 100 characters)."],
                "saved": False,
            },
            status=422,
        )
    services.rename_session(session, form.cleaned_data["name"])
    return render(request, "training/session.html#autosave", {"saved": True})


@require_POST
def session_finish(request, pk):
    session = get_object_or_404(services.own_active_sessions(request.user), pk=pk)
    try:
        services.finish_session(session)
    except services.SessionError as error:
        messages.error(request, str(error))
        return htmx_aware_redirect(request, "training:session-detail", pk=session.pk)
    messages.success(request, f"Finished “{session.name}”.")
    return htmx_aware_redirect(request, "training:history-detail", pk=session.pk)


def htmx_aware_redirect(request, name, **kwargs):
    """Redirect; over htmx, tell htmx to load the page (HX-Redirect)."""
    if "HX-Request" in request.headers:
        response = HttpResponse()
        response["HX-Redirect"] = reverse(name, kwargs=kwargs)
        return response
    return redirect(name, **kwargs)


@require_POST
def session_discard(request, pk):
    session = get_object_or_404(services.own_active_sessions(request.user), pk=pk)
    services.discard_session(session)
    messages.success(request, f"Discarded “{session.name}”.")
    return redirect(f"{reverse('training:workout')}?list")


def history_detail(request, pk):
    """A completed workout: its exercises and checked sets, Edit, and Delete."""
    session = get_object_or_404(services.own_finished_sessions(request.user), pk=pk)
    context = {
        "tab": "history",
        "session": session,
        "cards": services.session_cards(session),
    }
    return render(request, "training/history_detail.html", context)


@require_POST
def history_delete(request, pk):
    session = get_object_or_404(services.own_finished_sessions(request.user), pk=pk)
    services.delete_completed_workout(session)
    messages.success(request, f"Deleted “{session.name}”.")
    return redirect("training:history")


def history_edit(request, pk):
    """Edit mode for a completed workout: one form, nothing saved until Save.

    - GET with ``picker``: the exercise picker results (htmx).
    - POST with ``action``: an unsaved add/addset/up/down; returns the rows (htmx).
    - POST without ``action``: Save Changes (validates all, saves atomically).
    """
    session = get_object_or_404(services.own_finished_sessions(request.user), pk=pk)
    addable = services.picker_exercises(request.user)
    context = {
        "tab": "history",
        "session": session,
        "edit_url": request.path,
        # Sets that have a video, for the "Remove video" lines.
        "video_ids": {
            str(pk)
            for pk in SessionSet.objects.filter(session_exercise__session=session)
            .exclude(video="")
            .values_list("pk", flat=True)
        },
    }

    if request.method == "GET" and "picker" in request.GET:
        added = {
            value
            for key, value in request.GET.items()
            if key.startswith("ex-") and key.endswith("-exercise")
        }
        q = request.GET.get("q", "").strip()[:100]
        results = addable.filter(name__icontains=q) if q else addable
        context |= {
            "results": results.order_by(Lower("name"), "pk"),
            "added": added,
        }
        return render(request, "training/history_edit.html#picker", context)

    if request.method == "POST":
        name_form = WorkoutNameForm(request.POST)
        ex_formset = EditExerciseFormSet(request.POST, prefix="ex")
        set_formset = EditSetFormSet(request.POST, prefix="set")
        action = request.POST.get("action", "")
        if action:
            rows = edit_rows_as_typed(ex_formset, set_formset)
            rows = services.apply_edit_action(rows, action, addable)
            ex_initial, set_initial = services.flatten_edit_rows(rows)
            context["changed"] = True  # so Cancel asks first
            context |= edit_context(
                request.user,
                EditExerciseFormSet(initial=ex_initial, prefix="ex"),
                EditSetFormSet(initial=set_initial, prefix="set"),
            )
            return render(request, "training/history_edit.html#edit_rows", context)
        if name_form.is_valid() and ex_formset.is_valid() and set_formset.is_valid():
            try:
                rows = services.nest_edit_rows(
                    [f.cleaned_data for f in ex_formset.forms],
                    [f.cleaned_data for f in set_formset.forms],
                )
                services.save_completed_workout(
                    request.user, session, name_form.cleaned_data["name"], rows
                )
            except services.UnknownRow as error:
                raise Http404 from error
            except services.SessionError as error:
                context["save_errors"] = [str(error)]
            else:
                messages.success(request, "Saved changes.")
                return redirect("training:history-detail", pk=session.pk)
        status = 422
    else:
        name_form = WorkoutNameForm(initial={"name": session.name})
        ex_initial, set_initial = services.flatten_edit_rows(
            services.workout_edit_rows(session)
        )
        ex_formset = EditExerciseFormSet(initial=ex_initial, prefix="ex")
        set_formset = EditSetFormSet(initial=set_initial, prefix="set")
        status = 200
    context |= {"name_form": name_form} | edit_context(
        request.user, ex_formset, set_formset
    )
    return render(request, "training/history_edit.html", context, status=status)


def edit_rows_as_typed(ex_formset, set_formset):
    """Edit-mode rows from the posted values as typed (for unsaved actions)."""

    def as_int(value):
        return int(value) if str(value or "").isdigit() else None

    exercises = [
        {
            "id": as_int(f["id"].value()),
            "exercise": as_int(f["exercise"].value()),
            "remove": bool(f["remove"].value()),
        }
        for f in ex_formset.forms
    ]
    sets = [
        {
            "id": as_int(f["id"].value()),
            "ex": as_int(f["ex"].value()),
            **{name: f[name].value() for name in ("weight", "reps", "rpe")},
            "done": bool(f["done"].value()),
            "remove": bool(f["remove"].value()),
            "remove_video": bool(f["remove_video"].value()),
        }
        for f in set_formset.forms
    ]
    try:
        return services.nest_edit_rows(exercises, sets)
    except services.UnknownRow as error:
        raise Http404 from error


def edit_context(user, ex_formset, set_formset):
    """Group the set forms under their exercise forms, with exercise names."""
    ids = [f["exercise"].value() for f in ex_formset.forms]
    names = {
        str(e.pk): e
        for e in services.visible_exercises(user).filter(
            pk__in=[i for i in ids if str(i).isdigit()]
        )
    }
    cards = [
        {"index": i, "form": f, "exercise": names.get(str(ids[i])), "sets": []}
        for i, f in enumerate(ex_formset.forms)
    ]
    for f in set_formset.forms:
        index = f["ex"].value()
        if str(index).isdigit() and int(index) < len(cards):
            cards[int(index)]["sets"].append(f)
    return {"ex_formset": ex_formset, "set_formset": set_formset, "cards": cards}


def own_set_or_404(request, session_pk, set_pk):
    try:
        return services.own_set(request.user, session_pk, set_pk)
    except SessionSet.DoesNotExist as error:
        raise Http404 from error


def render_video_sheet(request, session_set, status=200, **extra):
    """The sheet body, plus (out of band) the set's video button. Nothing
    else on the page is touched, so inputs being typed in are left alone."""
    context = {
        "session_set": session_set,
        "session": session_set.session_exercise.session,
        "oob": True,
        **extra,
    }
    return render(request, "training/partials/video_sheet.html", context, status=status)


@require_GET
def set_video_sheet(request, session_pk, set_pk):
    return render_video_sheet(request, own_set_or_404(request, session_pk, set_pk))


@require_POST
def set_video_upload(request, session_pk, set_pk):
    """Attach a video, or replace it in an active workout (PRD 42, 44)."""
    session_set = own_set_or_404(request, session_pk, set_pk)
    form = VideoForm(request.POST, request.FILES)
    errors = []
    if form.is_valid():
        try:
            services.attach_video(session_set, form.cleaned_data["video"])
        except services.SessionError as error:
            errors.append(str(error))
    session_set.refresh_from_db()
    status = 422 if form.errors or errors else 200
    return render_video_sheet(
        request, session_set, status=status, form=form, errors=errors
    )


@require_POST
def set_video_remove(request, session_pk, set_pk):
    """Remove a set's video in an active workout (after the sheet's confirm)."""
    session_set = own_set_or_404(request, session_pk, set_pk)
    errors = []
    try:
        services.remove_video(session_set)
    except services.SessionError as error:
        errors.append(str(error))
    session_set.refresh_from_db()
    return render_video_sheet(
        request, session_set, status=422 if errors else 200, errors=errors
    )


@require_GET
def set_video(request, session_pk, set_pk):
    """Play a set's video: only its owner, with HTTP Range support (PRD 43, 45)."""
    session_set = own_set_or_404(request, session_pk, set_pk)
    if not session_set.video:
        raise Http404
    return stream_video(request, session_set.video)


VIDEO_CONTENT_TYPES = {".mp4": "video/mp4", ".mov": "video/quicktime"}
RANGE_RE = re.compile(r"^bytes=(\d*)-(\d*)$")
CHUNK_BYTES = 64 * 1024


class FileRange:
    """Streams ``length`` bytes of an open file from ``start``, in chunks.

    Django closes it (and so the file) when the response is closed, whether
    or not streaming finished or even started.
    """

    def __init__(self, handle, start, length):
        self.handle = handle
        self.handle.seek(start)
        self.remaining = length

    def __iter__(self):
        while self.remaining > 0:
            data = self.handle.read(min(CHUNK_BYTES, self.remaining))
            if not data:
                break
            self.remaining -= len(data)
            yield data

    def close(self):
        self.handle.close()


def stream_video(request, video):
    """The video file, streamed from disk. A single ``Range: bytes=`` range
    gives 206 (or 416 if it can't be satisfied); anything else gives the whole
    file with 200, which RFC 9110 allows. Multi-range requests are ignored."""
    try:
        handle = video.storage.open(video.name, "rb")
    except FileNotFoundError as error:
        raise Http404 from error
    size = handle.size
    content_type = VIDEO_CONTENT_TYPES.get(
        PurePath(video.name).suffix.lower(), "application/octet-stream"
    )
    match = RANGE_RE.match(request.headers.get("Range", ""))
    if not match or not (match[1] or match[2]):
        response = FileResponse(handle, content_type=content_type)
    else:
        if match[1]:  # bytes=first-[last]
            first = int(match[1])
            last = min(int(match[2]), size - 1) if match[2] else size - 1
            satisfiable = first < size and first <= last
        else:  # bytes=-suffix_length
            suffix = int(match[2])
            first, last = max(size - suffix, 0), size - 1
            satisfiable = suffix > 0 and size > 0
        if not satisfiable:
            handle.close()
            response = HttpResponse(status=416)
            response["Content-Range"] = f"bytes */{size}"
        else:
            length = last - first + 1
            response = StreamingHttpResponse(
                FileRange(handle, first, length),
                status=206,
                content_type=content_type,
            )
            response["Content-Length"] = str(length)
            response["Content-Range"] = f"bytes {first}-{last}/{size}"
    response["Accept-Ranges"] = "bytes"
    response["Cache-Control"] = "private, no-store"
    response["X-Content-Type-Options"] = "nosniff"
    return response
