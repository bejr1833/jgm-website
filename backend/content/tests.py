from datetime import datetime, timedelta
from io import BytesIO

from django.contrib.auth.models import User
from django.core.files.uploadedfile import SimpleUploadedFile
from django.test import TestCase, override_settings
from django.utils import timezone
from PIL import Image

from .forms import EventAdminForm, EventServiceForm
from .models import Event, EventService


def png(size=(2400, 1200)):
    out = BytesIO()
    Image.new("RGB", size, (20, 40, 120)).save(out, "PNG")
    return SimpleUploadedFile("poster.png", out.getvalue(), content_type="image/png")


def form_data(**extra):
    data = {
        "title": "Christmas Service", "slug": "christmas-service", "description": "",
        "location": "Penuel Gospel Church",
        "event_date_0": "2099-12-25", "event_date_1": "7:30 AM",
        "end_date_0": "2099-12-25", "end_date_1": "13:00",
        "image_url": "", "registration_url": "", "is_published": "on",
    }
    data.update(extra)
    return data


class EventFormTests(TestCase):
    def test_12_hour_and_24_hour_times_and_blank_description(self):
        form = EventAdminForm(data=form_data())
        self.assertTrue(form.is_valid(), form.errors)
        start = timezone.localtime(form.cleaned_data["event_date"])
        self.assertEqual((start.hour, start.minute), (7, 30))
        self.assertEqual(timezone.localtime(form.cleaned_data["end_date"]).hour, 13)

    def test_any_minute_from_the_picker(self):
        form = EventAdminForm(data=form_data(event_date_1="18:45", end_date_1="9:15 PM"))
        self.assertTrue(form.is_valid(), form.errors)
        self.assertEqual(timezone.localtime(form.cleaned_data["event_date"]).minute, 45)

    def test_end_before_start_is_refused(self):
        form = EventAdminForm(data=form_data(end_date_1="6:00 AM"))
        self.assertFalse(form.is_valid())
        self.assertIn("end_date", form.errors)

    def test_widget_uses_native_pickers(self):
        html = str(EventAdminForm()["event_date"])
        self.assertIn('type="date"', html)
        self.assertIn('type="time"', html)

    def test_poster_upload_is_resized_to_webp(self):
        form = EventAdminForm(data=form_data(), files={"poster_upload": png()})
        self.assertTrue(form.is_valid(), form.errors)
        event = form.save()
        image = Image.open(BytesIO(bytes(event.poster)))
        self.assertEqual(image.format, "WEBP")
        self.assertEqual(max(image.size), 1600)

    def test_remove_poster(self):
        event = EventAdminForm(data=form_data(), files={"poster_upload": png()}).save()
        form = EventAdminForm(data=form_data(remove_poster="on"), instance=event)
        self.assertTrue(form.is_valid(), form.errors)
        self.assertIsNone(form.save().poster)


class EventApiTests(TestCase):
    def setUp(self):
        Event.objects.all().delete()  # start without the seeded events

    def test_events_list_points_at_uploaded_poster(self):
        form = EventAdminForm(data=form_data(), files={"poster_upload": png((800, 1000))})
        self.assertTrue(form.is_valid(), form.errors)
        event = form.save()
        data = self.client.get("/api/events/").json()["results"]
        self.assertIn(f"/api/events/{event.pk}/poster/", data[0]["image_url"])
        poster = self.client.get(f"/api/events/{event.pk}/poster/")
        self.assertEqual(poster["Content-Type"], "image/webp")
        self.assertEqual(Image.open(BytesIO(poster.content)).size, (800, 1000))

    def test_pasted_link_used_without_upload(self):
        Event.objects.create(title="A", slug="a", location="X", is_published=True,
                             event_date=timezone.now() + timedelta(days=1),
                             image_url="https://example.com/p.jpg")
        self.assertEqual(self.client.get("/api/events/").json()["results"][0]["image_url"],
                         "https://example.com/p.jpg")

    @override_settings(STORAGES={
        "default": {"BACKEND": "django.core.files.storage.FileSystemStorage"},
        "staticfiles": {"BACKEND": "django.contrib.staticfiles.storage.StaticFilesStorage"},
    })
    def test_admin_add_page_renders(self):
        User.objects.create_superuser("admin", "admin@example.com", "pw")
        self.client.login(username="admin", password="pw")
        page = self.client.get("/admin/content/event/add/")
        self.assertEqual(page.status_code, 200)
        self.assertContains(page, 'type="time"')
        self.assertContains(page, 'enctype="multipart/form-data"')


class EventServicesTests(TestCase):
    def setUp(self):
        Event.objects.all().delete()  # start without the seeded events

    def test_service_form_accepts_12_hour_time(self):
        form = EventServiceForm(data={"name": "Second service", "start_time": "10:30 AM"})
        self.assertTrue(form.is_valid(), form.errors)
        self.assertEqual(form.cleaned_data["start_time"].strftime("%H:%M"), "10:30")

    def test_api_lists_services_in_time_order(self):
        event = Event.objects.create(title="Christmas", slug="xmas", location="PGC", is_published=True,
                                     event_date=timezone.now() + timedelta(days=2))
        EventService.objects.create(event=event, name="Second service", start_time="10:30")
        EventService.objects.create(event=event, name="First service", start_time="07:30")
        services = self.client.get("/api/events/").json()["results"][0]["services"]
        self.assertEqual([(s["name"], s["start_time"]) for s in services],
                         [("First service", "07:30"), ("Second service", "10:30")])


class SeededEventsTests(TestCase):
    def test_watch_night_is_listed(self):
        e = Event.objects.get(slug="watch-night-service-2026")
        self.assertTrue(e.is_published)
        self.assertEqual(timezone.localtime(e.event_date).strftime("%Y-%m-%d %H:%M"), "2026-12-31 19:00")
        self.assertTrue(e.image_url.endswith("/assets/img/events/watch-night-2026-v2.webp"))


class ChristmasServicesMigrationTests(TestCase):
    def test_adds_both_services_once(self):
        from datetime import datetime
        from importlib import import_module
        from zoneinfo import ZoneInfo
        from django.apps import apps
        migration = import_module("content.migrations.0007_christmas_services_2026")
        event = Event.objects.create(title="Christmas Service", slug="christmas-service", location="PGC",
                                     event_date=datetime(2026, 12, 25, 7, 30, tzinfo=ZoneInfo("Asia/Kolkata")))
        migration.add_services(apps, None)
        migration.add_services(apps, None)
        self.assertEqual([(s.name, s.start_time.strftime("%H:%M")) for s in event.services.all()],
                         [("First service", "07:30"), ("Second service", "10:30")])


class NewPostersMigrationTests(TestCase):
    def test_new_year_has_three_services(self):
        e = Event.objects.get(slug="new-year-services-2027")
        self.assertEqual(timezone.localtime(e.event_date).strftime("%Y-%m-%d %H:%M"), "2027-01-01 07:30")
        self.assertEqual([s.start_time.strftime("%H:%M") for s in e.services.all()], ["07:30", "10:30", "18:00"])

    def test_christmas_gets_the_new_poster(self):
        from datetime import datetime
        from importlib import import_module
        from zoneinfo import ZoneInfo
        from django.apps import apps
        Event.objects.create(title="Christmas Service", slug="christmas-service", location="PGC",
                             poster=b"old", poster_type="image/webp",
                             event_date=datetime(2026, 12, 25, 7, 30, tzinfo=ZoneInfo("Asia/Kolkata")))
        import_module("content.migrations.0008_new_posters_and_new_year_2027").update_events(apps, None)
        e = Event.objects.get(slug="christmas-service")
        self.assertIsNone(e.poster)
        self.assertTrue(e.image_url.endswith("/christmas-2026.webp"))
        self.assertEqual(Event.objects.filter(slug="new-year-services-2027").count(), 1)

    def test_christmas_uses_the_wide_poster(self):
        from importlib import import_module
        from django.apps import apps
        base = "https://jgm.church/assets/img/events/"
        Event.objects.create(title="Christmas", slug="xmas", location="PGC", event_date=timezone.now(),
                             image_url=base + "christmas-2026.webp")
        import_module("content.migrations.0009_christmas_wide_poster").Migration.operations[0].code(apps, None)
        self.assertEqual(Event.objects.get(slug="xmas").image_url, base + "christmas-2026-wide.webp")
