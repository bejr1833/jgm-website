from datetime import time

from django.db import migrations

# Only the 8 AM and 6 PM services are streamed on YouTube;
# the 6 AM and 10 AM services are in person only.
IN_PERSON_ONLY = [time(6, 0), time(10, 0)]


def mark_in_person(apps, schema_editor):
    ServiceSchedule = apps.get_model("core", "ServiceSchedule")
    ServiceSchedule.objects.filter(start_time__in=IN_PERSON_ONLY).update(is_streamed=False)


def unmark(apps, schema_editor):
    ServiceSchedule = apps.get_model("core", "ServiceSchedule")
    ServiceSchedule.objects.filter(start_time__in=IN_PERSON_ONLY).update(is_streamed=True)


class Migration(migrations.Migration):

    dependencies = [
        ("core", "0004_serviceschedule_is_streamed"),
    ]

    operations = [
        migrations.RunPython(mark_in_person, unmark),
    ]
