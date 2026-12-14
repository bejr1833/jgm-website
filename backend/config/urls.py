from django.contrib import admin
from django.urls import path, include
from django.views.generic import RedirectView

urlpatterns = [
    # The backend has no home page: send its bare address to the admin login
    path("", RedirectView.as_view(url="/admin/", permanent=False)),
    path("admin/", admin.site.urls),
    path("api/", include("submissions.urls")),
    path("api/", include("core.urls")),
    path("api/", include("content.urls")),
    path("api/giving/", include("giving.urls")),
]
