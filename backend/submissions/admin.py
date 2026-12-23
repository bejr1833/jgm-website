from django.contrib import admin
from .models import PrayerRequest
from .models import PrayerRequest, Question


@admin.register(PrayerRequest)
class PrayerRequestAdmin(admin.ModelAdmin):

    list_display = (
        "full_name",
        "email",
        "status",
        "is_confidential",
        "in_sheet",
        "created_at",
    )

    list_filter = (
        "status",
        "in_sheet",
        "is_confidential",
        "created_at",
    )

    search_fields = (
        "full_name",
        "email",
        "phone",
        "request_text",
    )

    readonly_fields = (
        "in_sheet",
        "created_at",
        "updated_at",
    )

    ordering = ("-created_at",)

    date_hierarchy = "created_at"

    list_per_page = 25


@admin.register(Question)
class QuestionAdmin(admin.ModelAdmin):
    list_display = ("name", "email", "in_sheet", "created_at")
    search_fields = ("name", "email", "message")
    list_filter = ("in_sheet", "created_at")
    readonly_fields = ("in_sheet", "created_at")