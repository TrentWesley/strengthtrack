from django.urls import path

from . import views

app_name = "training"

urlpatterns = [
    path("workout/", views.workout, name="workout"),
    path("history/", views.history, name="history"),
    path("templates/new/", views.template_create, name="template-create"),
    path("templates/<int:pk>/edit/", views.template_edit, name="template-edit"),
    path("templates/<int:pk>/delete/", views.template_delete, name="template-delete"),
    path(
        "sessions/start/<int:template_pk>/", views.session_start, name="session-start"
    ),
    path(
        "sessions/start-empty/", views.session_start_empty, name="session-start-empty"
    ),
    path("sessions/<int:pk>/", views.session_detail, name="session-detail"),
    path("sessions/<int:pk>/rename/", views.session_rename, name="session-rename"),
    path("sessions/<int:pk>/finish/", views.session_finish, name="session-finish"),
    path("sessions/<int:pk>/discard/", views.session_discard, name="session-discard"),
    path(
        "sessions/<int:session_pk>/sets/<int:set_pk>/",
        views.set_update,
        name="set-update",
    ),
    path(
        "sessions/<int:session_pk>/sets/<int:set_pk>/check/",
        views.set_check,
        name="set-check",
    ),
    path("history/<int:pk>/", views.history_detail, name="history-detail"),
    path("exercises/", views.exercises, name="exercises"),
    path("exercises/new/", views.exercise_create, name="exercise-create"),
    path("exercises/<int:pk>/", views.exercise_detail, name="exercise-detail"),
    path("exercises/<int:pk>/edit/", views.exercise_edit, name="exercise-edit"),
    path("exercises/<int:pk>/delete/", views.exercise_delete, name="exercise-delete"),
    path(
        "exercises/<int:pk>/restore/", views.exercise_restore, name="exercise-restore"
    ),
]
