
from django.urls import path

from .views import live_tracker, recent_services

urlpatterns = [
    path(
        "live-tracker/",
        live_tracker,
        name="live-tracker",
    ),
    path(
        "recent-services/",
        recent_services,
        name="recent-services",
    ),
]
