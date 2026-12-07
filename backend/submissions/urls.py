from django.urls import path
from .views import (
    PrayerRequestCreateAPIView,
    QuestionCreateAPIView,
)

urlpatterns = [
    path(
        "prayer-requests/",
        PrayerRequestCreateAPIView.as_view(),
        name="prayer-request-create",
    ),
    path(
        "questions/",
        QuestionCreateAPIView.as_view(),
        name="question-create",
    ),
]