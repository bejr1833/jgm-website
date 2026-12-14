
from django.urls import path

from .views import live_tracker

urlpatterns = [
    path(
        "live-tracker/",
        live_tracker,
        name="live-tracker",
    ),
]
