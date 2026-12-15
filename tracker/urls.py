from django.urls import path

from tracker.apps import TrackerConfig
from tracker.views import (
    HabitListCreateAPIView,
    PublicHabitListAPIView,
    HabitRetrieveUpdateDestroyAPIView,
)

app_name = TrackerConfig.name

urlpatterns = [
    path("", HabitListCreateAPIView.as_view(), name="habit_list_create"),
    path("public/", PublicHabitListAPIView.as_view(), name="public_habits"),
    path("<int:pk>/", HabitRetrieveUpdateDestroyAPIView.as_view(), name="habit_detail"),
]
