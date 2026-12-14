
from rest_framework.views import APIView
from rest_framework.response import Response
from rest_framework import status
from rest_framework.permissions import AllowAny
from rest_framework.throttling import ScopedRateThrottle

from .serializers import DonationEnquirySerializer


class DonationEnquiryCreateAPIView(APIView):
    permission_classes = [AllowAny]
    throttle_classes = [ScopedRateThrottle]
    throttle_scope = "donation_enquiry"
    http_method_names = ["post", "options"]

    def post(self, request):
        # Silently discard submissions that fill the honeypot.
        if str(request.data.get("website", "")).strip():
            return Response(
                {
                    "success": True,
                    "message": "Thank you for your interest in supporting JGM. Our team will contact you.",
                },
                status=status.HTTP_201_CREATED,
            )

        serializer = DonationEnquirySerializer(data=request.data)

        if serializer.is_valid():
            serializer.save()
            return Response(
                {
                    "success": True,
                    "message": "Thank you for your interest in supporting JGM. Our team will contact you.",
                },
                status=status.HTTP_201_CREATED,
            )

        return Response(
            {"success": False, "errors": serializer.errors},
            status=status.HTTP_400_BAD_REQUEST,
        )
