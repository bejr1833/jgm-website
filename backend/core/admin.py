from django.contrib import admin
from .models import ServiceSchedule


@admin.register(ServiceSchedule)
class ServiceScheduleAdmin(admin.ModelAdmin):

    list_display = (
        "name",
        "start_time",
        "end_time",
        "is_live",
        "is_active",
    )

    list_editable = (
        "is_live",
        "is_active",
    )

    list_filter = (
        "is_live",
        "is_active",
    )

    search_fields = ("name",)

    ordering = ("display_order", "start_time")