from django.urls import path

from . import views

app_name = "training"

urlpatterns = [
    path("workout/", views.workout, name="workout"),
    path("history/", views.history, name="history"),
    path("exercises/", views.exercises, name="exercises"),
]
