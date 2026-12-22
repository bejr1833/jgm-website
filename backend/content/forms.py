from io import BytesIO

from django import forms
from django.core.exceptions import ValidationError
from PIL import Image, ImageOps

from .models import Event, EventService

# Typed times are accepted as 18:30, 6:30 PM, 6:30pm or 6 PM.
TIME_FORMATS = ["%H:%M", "%H:%M:%S", "%I:%M %p", "%I:%M%p", "%I %p", "%I%p"]
DATE_FORMATS = ["%Y-%m-%d", "%d-%m-%Y", "%d/%m/%Y"]

POSTER_MAX_BYTES = 15 * 1024 * 1024
POSTER_MAX_SIDE = 1600


class PickerSplitDateTimeWidget(forms.SplitDateTimeWidget):
    """The browser's own date and time pickers: any time, to the minute."""

    def __init__(self, attrs=None):
        super().__init__(
            attrs=attrs,
            date_format="%Y-%m-%d",
            time_format="%H:%M",
            date_attrs={"type": "date"},
            time_attrs={"type": "time", "step": 60},
        )


class PickerDateTimeField(forms.SplitDateTimeField):
    widget = PickerSplitDateTimeWidget

    def __init__(self, **kwargs):
        kwargs.setdefault("input_date_formats", DATE_FORMATS)
        kwargs.setdefault("input_time_formats", TIME_FORMATS)
        super().__init__(**kwargs)


def poster_to_webp(upload):
    """Resize an uploaded poster to at most 1600px and return WebP bytes."""
    if upload.size > POSTER_MAX_BYTES:
        raise ValidationError("The poster is too large. Please upload an image under 15 MB.")
    try:
        image = Image.open(upload)
        image = ImageOps.exif_transpose(image)
    except Exception:
        raise ValidationError("This file could not be read as an image. Use JPG, PNG or WebP.")
    image = image.convert("RGBA" if "A" in image.getbands() else "RGB")
    image.thumbnail((POSTER_MAX_SIDE, POSTER_MAX_SIDE))
    out = BytesIO()
    image.save(out, "WEBP", quality=85, method=6)
    return out.getvalue()


class EventAdminForm(forms.ModelForm):
    event_date = PickerDateTimeField(label="Starts")
    end_date = PickerDateTimeField(
        label="Ends",
        required=False,
        help_text="Optional and not shown on the website. Keeps the event listed until then "
                  "(otherwise it drops off once it starts).",
    )
    poster_upload = forms.ImageField(
        label="Upload poster",
        required=False,
        help_text="JPG, PNG or WebP. It is resized and shown on the Events page.",
    )
    remove_poster = forms.BooleanField(label="Remove uploaded poster", required=False)

    class Meta:
        model = Event
        fields = "__all__"
        labels = {"image_url": "Poster link (optional)"}

    def clean_poster_upload(self):
        upload = self.cleaned_data.get("poster_upload")
        if upload:
            self.poster_bytes = poster_to_webp(upload)
        return upload

    def clean(self):
        data = super().clean()
        start, end = data.get("event_date"), data.get("end_date")
        if start and end and end < start:
            self.add_error("end_date", "The event cannot end before it starts.")
        return data

    def save(self, commit=True):
        event = super().save(commit=False)
        if getattr(self, "poster_bytes", None):
            event.poster = self.poster_bytes
            event.poster_type = "image/webp"
        elif self.cleaned_data.get("remove_poster"):
            event.poster = None
            event.poster_type = ""
        if commit:
            event.save()
        return event


class PickerTimeField(forms.TimeField):
    widget = forms.TimeInput(format="%H:%M", attrs={"type": "time", "step": 60})

    def __init__(self, **kwargs):
        kwargs.setdefault("input_formats", TIME_FORMATS)
        super().__init__(**kwargs)


class EventServiceForm(forms.ModelForm):
    start_time = PickerTimeField(label="Starts")

    class Meta:
        model = EventService
        fields = ("name", "start_time")
