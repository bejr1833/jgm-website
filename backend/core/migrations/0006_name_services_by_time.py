from django.db import migrations

# Name each Sunday service by its time so first-time visitors understand it.
RENAMES = [
    ("First Service", "6 AM Service"),
    ("Second Service", "8 AM Live Service"),
    ("Third Service", "10 AM Service"),
    ("Evening Service", "6 PM Live Service"),
]


def rename(apps, schema_editor, pairs=RENAMES):
    ServiceSchedule = apps.get_model("core", "ServiceSchedule")
    for old, new in pairs:
        if not ServiceSchedule.objects.filter(name=new).exists():
            ServiceSchedule.objects.filter(name=old).update(name=new)


def undo(apps, schema_editor):
    rename(apps, schema_editor, [(new, old) for old, new in RENAMES])


class Migration(migrations.Migration):

    dependencies = [
        ("core", "0005_in_person_6am_10am"),
    ]

    operations = [
        migrations.RunPython(rename, undo),
    ]
