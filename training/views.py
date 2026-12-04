from django.contrib import messages
from django.core.paginator import Paginator
from django.db.models.functions import Lower
from django.shortcuts import get_object_or_404, redirect, render
from django.utils.cache import patch_vary_headers
from django.views.decorators.http import require_POST

from . import services
from .forms import (
    ExerciseForm,
    LibraryFilterForm,
    TemplateNameForm,
    TemplateRowFormSet,
)

LIBRARY_PAGE_SIZE = 25


def is_htmx_partial(request):
    """An htmx request that wants a fragment (not a history restore)."""
    return (
        "HX-Request" in request.headers
        and "HX-History-Restore-Request" not in request.headers
    )


def workout(request):
    context = {"tab": "workout", "templates": services.user_templates(request.user)}
    return render(request, "training/workout.html", context)


def history(request):
    return render(request, "training/history.html", {"tab": "history"})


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
        "rep_maxes": range(1, 13),
        "will_archive": not exercise.is_builtin
        and services.exercise_is_in_use(exercise),
    }
    return render(request, "training/exercise_detail.html", context)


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
