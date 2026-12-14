from django.contrib import admin
from .models import DonationEnquiry


@admin.register(DonationEnquiry)
class DonationEnquiryAdmin(admin.ModelAdmin):

    list_display = (
        "full_name",
        "email",
        "phone",
        "status",
        "consent_to_contact",
        "created_at",
    )

    list_filter = (
        "status",
        "created_at",
    )

    search_fields = (
        "full_name",
        "email",
        "phone",
        "message",
    )

    readonly_fields = (
        "created_at",
        "updated_at",
    )

    list_editable = ("status",)

    ordering = ("-created_at",)

    date_hierarchy = "created_at"

    list_per_page = 25
