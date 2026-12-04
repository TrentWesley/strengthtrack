from django.contrib import messages
from django.core.paginator import Paginator
from django.shortcuts import get_object_or_404, redirect, render
from django.utils.cache import patch_vary_headers
from django.views.decorators.http import require_POST

from . import services
from .forms import ExerciseForm, LibraryFilterForm

LIBRARY_PAGE_SIZE = 25


def is_htmx_partial(request):
    """An htmx request that wants a fragment (not a history restore)."""
    return (
        "HX-Request" in request.headers
        and "HX-History-Restore-Request" not in request.headers
    )


def workout(request):
    return render(request, "training/workout.html", {"tab": "workout"})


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
    context = {"tab": "exercises", "exercise": exercise, "rep_maxes": range(1, 13)}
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
    services.delete_or_archive_exercise(exercise)
    messages.success(request, f"Deleted “{exercise.name}”.")
    return redirect("training:exercises")


@require_POST
def exercise_restore(request, pk):
    exercise = get_object_or_404(services.own_exercises(request.user), pk=pk)
    services.restore_exercise(exercise)
    messages.success(request, f"Restored “{exercise.name}”.")
    return redirect("training:exercise-detail", pk=exercise.pk)
