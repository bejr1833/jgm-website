from django.contrib import admin
from .models import Event, Ministry, Programme, Update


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


@admin.register(Event)
class EventAdmin(admin.ModelAdmin):
    list_display = ("title", "event_date", "location", "is_published", "is_featured")
    list_filter = ("is_published", "is_featured", "event_date")
    search_fields = ("title", "description", "location")
    prepopulated_fields = {"slug": ("title",)}
    ordering = ("event_date",)
    date_hierarchy = "event_date"


@admin.register(Update)
class UpdateAdmin(admin.ModelAdmin):
    list_display = ("title", "kind", "published_at", "is_published", "is_pinned")
    list_editable = ("is_published", "is_pinned")
    list_filter = ("kind", "is_published", "is_pinned")
    search_fields = ("title", "summary")
    date_hierarchy = "published_at"
