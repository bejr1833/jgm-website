from django.contrib import admin
from django.urls import reverse
from django.utils.html import format_html

from .forms import EventAdminForm, EventServiceForm
from .models import Event, EventService, Ministry, Programme, Update


@admin.register(Programme)
class ProgrammeAdmin(admin.ModelAdmin):
    list_display = ("title", "day", "start_time", "location", "is_active")
    list_filter = ("day", "is_active")
    search_fields = ("title", "description", "location")
    prepopulated_fields = {"slug": ("title",)}
    ordering = ("sort_order", "start_time")


@admin.register(Ministry)
class MinistryAdmin(admin.ModelAdmin):
    list_display = ("name", "contact_email", "is_active", "sort_order")
    list_filter = ("is_active",)
    search_fields = ("name", "description")
    prepopulated_fields = {"slug": ("name",)}
    ordering = ("sort_order", "name")


class EventServiceInline(admin.TabularInline):
    model = EventService
    form = EventServiceForm
    extra = 2
    max_num = 6


@admin.register(Event)
class EventAdmin(admin.ModelAdmin):
    inlines = (EventServiceInline,)
    list_display = ("title", "event_date", "location", "is_published", "is_featured")
    list_filter = ("is_published", "is_featured", "event_date")
    search_fields = ("title", "description", "location")
    prepopulated_fields = {"slug": ("title",)}
    ordering = ("event_date",)
    date_hierarchy = "event_date"
    form = EventAdminForm
    readonly_fields = ("poster_preview",)
    fieldsets = (
        (None, {"fields": ("title", "slug", "description", "location")}),
        ("When", {
            "fields": ("event_date", "end_date"),
            "description": "Date and time of the event (the first service). "
                           "More than one service? Add each one under Services below.",
        }),
        ("Poster", {"fields": ("poster_preview", "poster_upload", "remove_poster", "image_url")}),
        ("Links and visibility", {"fields": ("registration_url", "is_published", "is_featured")}),
    )

    @admin.display(description="Current poster")
    def poster_preview(self, obj):
        if obj and obj.poster:
            url = reverse("event-poster", args=[obj.pk])
            return format_html('<img src="{}?v={}" alt="" style="max-width:240px;border-radius:8px">',
                               url, int(obj.updated_at.timestamp()))
        return "No poster uploaded yet."


@admin.register(Update)
class UpdateAdmin(admin.ModelAdmin):
    list_display = ("title", "kind", "published_at", "is_published", "is_pinned")
    list_editable = ("is_published", "is_pinned")
    list_filter = ("kind", "is_published", "is_pinned")
    search_fields = ("title", "summary")
    date_hierarchy = "published_at"
