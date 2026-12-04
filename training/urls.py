from django.urls import path

from . import views

app_name = "training"

urlpatterns = [
    path("workout/", views.workout, name="workout"),
    path("history/", views.history, name="history"),
    path("templates/new/", views.template_create, name="template-create"),
    path("templates/<int:pk>/edit/", views.template_edit, name="template-edit"),
    path("templates/<int:pk>/delete/", views.template_delete, name="template-delete"),
    path("templates/<int:pk>/move/", views.template_move, name="template-move"),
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
    path(
        "sessions/<int:session_pk>/sets/<int:set_pk>/remove/",
        views.set_remove,
        name="set-remove",
    ),
    path(
        "sessions/<int:pk>/exercises/",
        views.session_exercise_picker,
        name="session-exercise-picker",
    ),
    path(
        "sessions/<int:pk>/exercises/add/",
        views.session_exercise_add,
        name="session-exercise-add",
    ),
    path(
        "sessions/<int:session_pk>/exercises/<int:item_pk>/sets/add/",
        views.session_set_add,
        name="session-set-add",
    ),
    path(
        "sessions/<int:session_pk>/exercises/<int:item_pk>/move/",
        views.session_exercise_move,
        name="session-exercise-move",
    ),
    path(
        "sessions/<int:session_pk>/exercises/<int:item_pk>/remove/",
        views.session_exercise_remove,
        name="session-exercise-remove",
    ),
    path(
        "sessions/<int:session_pk>/sets/<int:set_pk>/video/",
        views.set_video,
        name="set-video",
    ),
    path(
        "sessions/<int:session_pk>/sets/<int:set_pk>/video/sheet/",
        views.set_video_sheet,
        name="set-video-sheet",
    ),
    path(
        "sessions/<int:session_pk>/sets/<int:set_pk>/video/remove/",
        views.set_video_remove,
        name="set-video-remove",
    ),
    path(
        "sessions/<int:session_pk>/sets/<int:set_pk>/video/upload/",
        views.set_video_upload,
        name="set-video-upload",
    ),
    path("history/<int:pk>/", views.history_detail, name="history-detail"),
    path("history/<int:pk>/edit/", views.history_edit, name="history-edit"),
    path("history/<int:pk>/delete/", views.history_delete, name="history-delete"),
    path("exercises/", views.exercises, name="exercises"),
    path("exercises/new/", views.exercise_create, name="exercise-create"),
    path("exercises/<int:pk>/", views.exercise_detail, name="exercise-detail"),
    path("exercises/<int:pk>/edit/", views.exercise_edit, name="exercise-edit"),
    path(
        "exercises/<int:pk>/history/",
        views.exercise_history,
        name="exercise-history",
    ),
    path("exercises/<int:pk>/delete/", views.exercise_delete, name="exercise-delete"),
    path(
        "exercises/<int:pk>/restore/", views.exercise_restore, name="exercise-restore"
    ),
]
