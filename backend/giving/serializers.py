from django.conf import settings
from rest_framework import serializers
from .models import DonationEnquiry


class DonationEnquirySerializer(serializers.ModelSerializer):

    class Meta:
        model = DonationEnquiry
        fields = [
            "full_name",
            "email",
            "phone",
            "message",
            "consent_to_contact",
        ]

    def validate_full_name(self, value):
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

    def validate(self, attrs):
        email = (attrs.get("email") or "").strip()
        phone = (attrs.get("phone") or "").strip()

        if not email and not phone:
            raise serializers.ValidationError(
                "Please provide either an email address or mobile number."
            )

        if not attrs.get("consent_to_contact", False):
            raise serializers.ValidationError(
                {"consent_to_contact": "Please agree to be contacted."}
            )

        attrs["email"] = email
        attrs["phone"] = phone

        return attrs
