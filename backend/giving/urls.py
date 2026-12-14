from django.urls import path
from .views import DonationEnquiryCreateAPIView

urlpatterns = [
    path(
        "enquiries/",
        DonationEnquiryCreateAPIView.as_view(),
        name="donation-enquiry-create",
    ),
]
