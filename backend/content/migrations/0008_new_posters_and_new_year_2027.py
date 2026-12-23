"""Christmas and Watch Night get their new posters (with Pastor Joshua Deeven),
and the New Year services (1 Jan 2027) are added to the Events page. Runs once."""
from datetime import date, datetime
from zoneinfo import ZoneInfo

from django.db import migrations

IST = ZoneInfo("Asia/Kolkata")
POSTERS = "https://jgm.church/assets/img/events/"
PLACE = "Penuel Gospel Church, Himagiri Nagar, Hyderabad"
WITH = "with Man of God Joshua Gummalla and Pastor Joshua Deeven."
NEW_YEAR_SLUG = "new-year-services-2027"


def update_events(apps, schema_editor):
    Event = apps.get_model("content", "Event")
    EventService = apps.get_model("content", "EventService")

    for event in Event.objects.filter(title__icontains="christmas"):
        if event.event_date.astimezone(IST).date() != date(2026, 12, 25):
            continue
        event.title = "Christmas Worship Services"
        event.location = PLACE
        event.description = event.description or f"Celebrate the birth of Jesus Christ {WITH}"
        event.image_url = POSTERS + "christmas-2026.webp"
        event.poster = None  # an uploaded poster would hide the new one
        event.poster_type = ""
        event.save()

    for event in Event.objects.filter(slug="watch-night-service-2026"):
        event.description = f"Close 2026 and welcome the new year in worship and prayer {WITH}"
        event.image_url = POSTERS + "watch-night-2026-v2.webp"
        event.poster = None
        event.poster_type = ""
        event.save()

    if not Event.objects.filter(slug=NEW_YEAR_SLUG).exists():
        event = Event.objects.create(
            title="New Year Services",
            slug=NEW_YEAR_SLUG,
            description=f"Begin 2027 in worship {WITH}",
            event_date=datetime(2027, 1, 1, 7, 30, tzinfo=IST),
            # Not shown on the site; keeps the event listed until the last service is over.
            end_date=datetime(2027, 1, 1, 21, 0, tzinfo=IST),
            location=PLACE,
            image_url=POSTERS + "new-year-2027.webp",
            is_published=True,
        )
        for name, start in (("First service", "07:30"), ("Second service", "10:30"), ("Third service", "18:00")):
            EventService.objects.create(event=event, name=name, start_time=start)


class Migration(migrations.Migration):
    dependencies = [("content", "0007_christmas_services_2026")]
    operations = [migrations.RunPython(update_events, migrations.RunPython.noop)]
