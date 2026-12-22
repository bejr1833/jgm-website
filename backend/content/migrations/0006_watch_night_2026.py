"""Adds the Watch Night Service (31 Dec 2026, 7 PM onwards) to the Events page.

Runs once. If an event with this slug already exists it is left as it is,
so edits made in the admin are never overwritten.
"""
from datetime import datetime
from zoneinfo import ZoneInfo

from django.db import migrations

IST = ZoneInfo("Asia/Kolkata")
SLUG = "watch-night-service-2026"


def add_event(apps, schema_editor):
    Event = apps.get_model("content", "Event")
    EventService = apps.get_model("content", "EventService")
    if Event.objects.filter(slug=SLUG).exists():
        return
    event = Event.objects.create(
        title="Watch Night Service",
        slug=SLUG,
        description="Close 2026 and welcome the new year in worship and prayer "
                    "with Man of God Joshua Gummalla.",
        event_date=datetime(2026, 12, 31, 19, 0, tzinfo=IST),
        end_date=datetime(2027, 1, 1, 1, 0, tzinfo=IST),
        location="Penuel Gospel Church, Himagiri Nagar, Hyderabad",
        image_url="https://jgm.church/assets/img/events/watch-night-2026.webp",
        is_published=True,
    )
    EventService.objects.create(event=event, name="Starts at", start_time="19:00")


def remove_event(apps, schema_editor):
    apps.get_model("content", "Event").objects.filter(slug=SLUG).delete()


class Migration(migrations.Migration):
    dependencies = [("content", "0005_event_services")]
    operations = [migrations.RunPython(add_event, remove_event)]
