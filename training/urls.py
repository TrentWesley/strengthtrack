from django.urls import path

from . import views

app_name = "training"

urlpatterns = [
    path("workout/", views.workout, name="workout"),
    path("history/", views.history, name="history"),
    path("templates/new/", views.template_create, name="template-create"),
    path("templates/<int:pk>/edit/", views.template_edit, name="template-edit"),
    path("templates/<int:pk>/delete/", views.template_delete, name="template-delete"),
    path("exercises/", views.exercises, name="exercises"),
    path("exercises/new/", views.exercise_create, name="exercise-create"),
    path("exercises/<int:pk>/", views.exercise_detail, name="exercise-detail"),
    path("exercises/<int:pk>/edit/", views.exercise_edit, name="exercise-edit"),
    path("exercises/<int:pk>/delete/", views.exercise_delete, name="exercise-delete"),
    path(
        "exercises/<int:pk>/restore/", views.exercise_restore, name="exercise-restore"
    ),
]
