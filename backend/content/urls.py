from django.urls import path

from .views import events_list, updates_list

urlpatterns = [
    path("updates/", updates_list, name="updates-list"),
    path("events/", events_list, name="events-list"),
]
