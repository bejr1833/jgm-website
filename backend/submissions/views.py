from rest_framework.views import APIView
from rest_framework.response import Response
from rest_framework import status
from rest_framework.permissions import AllowAny
from rest_framework.throttling import ScopedRateThrottle

from . import followup
from .serializers import PrayerRequestSerializer, QuestionSerializer



class PrayerRequestCreateAPIView(APIView):
    permission_classes = [AllowAny]
    throttle_classes = [ScopedRateThrottle]
    throttle_scope = "submission"
    http_method_names = ["post", "options"]

    def post(self, request):
        serializer = PrayerRequestSerializer(data=request.data)

        if serializer.is_valid():
            prayer = serializer.save()
            followup.start(prayer)  # Google Sheet + Brevo emails, in the background

            return Response(
                {
                    "success": True,
                    "message": (
                        "Your prayer request has been received. "
                        "Thank you for sharing it with us."
                    ),
                },
                status=status.HTTP_201_CREATED,
            )

        return Response(
            {
                "success": False,
                "errors": serializer.errors,
            },
            status=status.HTTP_400_BAD_REQUEST,
        )
class QuestionCreateAPIView(APIView):
    permission_classes = [AllowAny]
    throttle_classes = [ScopedRateThrottle]
    throttle_scope = "submission"
    http_method_names = ["post", "options"]

    def post(self, request):
        serializer = QuestionSerializer(data=request.data)

        if serializer.is_valid():
            serializer.save()
            followup.start()  # Google Sheet, in the background

            return Response(
                {
                    "success": True,
                    "message": "Your question has been received. Thank you!",
                },
                status=status.HTTP_201_CREATED,
            )

        return Response(
            {
                "success": False,
                "errors": serializer.errors,
            },
            status=status.HTTP_400_BAD_REQUEST,
        )
