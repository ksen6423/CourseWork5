from django.contrib import admin
from .models import Habits


@admin.register(Habits)
class HabitAdmin(admin.ModelAdmin):
    list_display = (
        "id",
        "user",
        "action",
        "time",
        "place",
        "period",
        "is_pleasant",
        "is_published",
    )
    list_filter = ("is_pleasant", "is_published", "period")
    search_fields = ("action", "place", "user__username")
