from django.contrib import admin

from .models import Flight


@admin.register(Flight)
class FlightAdmin(admin.ModelAdmin):
    list_display = [
        "departure",
        "arrival",
        "date",
        "price",
        "airline",
        "trip_type",
        "created_at",
    ]
    list_filter = ["trip_type", "airline"]
    search_fields = ["departure", "arrival", "airline"]
    ordering = ["-created_at"]
