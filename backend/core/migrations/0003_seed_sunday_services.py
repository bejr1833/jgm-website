from datetime import time

from django.db import migrations

# The four Sunday services shown on the website (6 AM, 8 AM, 10 AM, 6 PM).
# End times are estimates: adjust them in the admin under "Service Schedules".
SERVICES = [
    ("First Service", time(6, 0), time(7, 45), 1),
    ("Second Service", time(8, 0), time(9, 45), 2),
    ("Third Service", time(10, 0), time(12, 30), 3),
    ("Evening Service", time(18, 0), time(20, 0), 4),
]


def seed(apps, schema_editor):
    ServiceSchedule = apps.get_model("core", "ServiceSchedule")
    if ServiceSchedule.objects.exists():
        return  # never overwrite a schedule someone has already entered
    for name, start, end, order in SERVICES:
        ServiceSchedule.objects.create(
            name=name, start_time=start, end_time=end, display_order=order
        )


class Migration(migrations.Migration):

    dependencies = [
        ("core", "0002_streamsettings_alter_serviceschedule_stream_url"),
    ]

    operations = [
        migrations.RunPython(seed, migrations.RunPython.noop),
    ]
