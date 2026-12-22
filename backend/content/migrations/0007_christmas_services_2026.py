"""Adds the two Christmas 2026 services (7:30 AM and 10:30 AM) to the
Christmas event created in the admin. Runs once; skipped if that event
cannot be found or already lists its services."""
from datetime import date
from zoneinfo import ZoneInfo

from django.db import migrations

IST = ZoneInfo("Asia/Kolkata")


def add_services(apps, schema_editor):
    Event = apps.get_model("content", "Event")
    EventService = apps.get_model("content", "EventService")
    for event in Event.objects.filter(title__icontains="christmas"):
        if event.event_date.astimezone(IST).date() != date(2026, 12, 25):
            continue
        if EventService.objects.filter(event=event).exists():
            continue
        EventService.objects.create(event=event, name="First service", start_time="07:30")
        EventService.objects.create(event=event, name="Second service", start_time="10:30")


class Migration(migrations.Migration):
    dependencies = [("content", "0006_watch_night_2026")]
    operations = [migrations.RunPython(add_services, migrations.RunPython.noop)]
