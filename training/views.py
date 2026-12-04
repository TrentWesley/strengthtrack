from django.shortcuts import render


def workout(request):
    return render(request, "training/workout.html", {"tab": "workout"})


def history(request):
    return render(request, "training/history.html", {"tab": "history"})


def exercises(request):
    return render(request, "training/exercises.html", {"tab": "exercises"})
