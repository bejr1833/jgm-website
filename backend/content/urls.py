from django.urls import path

from .views import event_poster, events_list, updates_list

urlpatterns = [
    path("updates/", updates_list, name="updates-list"),
    path("events/", events_list, name="events-list"),
    path("events/<int:pk>/poster/", event_poster, name="event-poster"),
]
