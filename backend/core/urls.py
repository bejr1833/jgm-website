
from django.urls import path

from .views import health, live_tracker, recent_services

urlpatterns = [
    path("health/", health, name="health"),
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
