from django.conf import settings
from rest_framework import serializers
from .models import PrayerRequest, Question


class PrayerRequestSerializer(serializers.ModelSerializer):

    class Meta:
        model = PrayerRequest
        fields = [
            "full_name",
            "email",
            "phone",
            "request_text",
            "is_confidential",
        ]

    def validate_full_name(self, value):
        value = value.strip()

        if len(value) < 2:
            raise serializers.ValidationError(
                "Please enter a valid name."
            )

        return value

    def validate_request_text(self, value):
        value = value.strip()

        if len(value) > settings.MAX_FORM_TEXT:
            raise serializers.ValidationError(
                "Please keep this under 5,000 characters."
            )

        if len(value) < 10:
            raise serializers.ValidationError(
                "Please provide a little more detail."
            )

        return value    
from .models import PrayerRequest, Question


class QuestionSerializer(serializers.ModelSerializer):
    class Meta:
        model = Question
        fields = [
            "name",
            "email",
            "message",
        ]

    def validate_name(self, value):
        value = value.strip()

        if len(value) < 2:
            raise serializers.ValidationError(
                "Please enter a valid name."
            )

        return value

    def validate_message(self, value):
        value = value.strip()

        if len(value) > settings.MAX_FORM_TEXT:
            raise serializers.ValidationError(
                "Please keep this under 5,000 characters."
            )

        if len(value) < 10:
            raise serializers.ValidationError(
                "Please provide a little more detail."
            )

        return value