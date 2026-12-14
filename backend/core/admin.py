from django.contrib import admin

from .models import ServiceSchedule, StreamSettings


@admin.register(ServiceSchedule)
class ServiceScheduleAdmin(admin.ModelAdmin):

    list_display = (
        "name",
        "start_time",
        "end_time",
        "is_streamed",
        "is_live",
        "is_active",
        "stream_url",
    )

    list_editable = (
        "is_streamed",
        "is_live",
        "is_active",
        "stream_url",
    )

    list_filter = (
        "is_streamed",
        "is_live",
        "is_active",
    )

    search_fields = ("name",)

    ordering = ("display_order", "start_time")


@admin.register(StreamSettings)
class StreamSettingsAdmin(admin.ModelAdmin):
    list_display = ("__str__", "youtube_channel_url", "youtube_channel_id", "updated_at")

    def has_add_permission(self, request):
        return not StreamSettings.objects.exists()

    def has_delete_permission(self, request, obj=None):
        return False
