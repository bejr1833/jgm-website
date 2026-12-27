"""Fill in the JGM YouTube channel when the live stream settings are blank
(a fresh database, e.g. after moving to Neon). Settings already entered in
the admin are left alone."""

from django.db import migrations

CHANNEL_URL = "https://www.youtube.com/@jgmpgc"
CHANNEL_ID = "UC3Luqv5blbhS7QtIDxNDSaA"


def seed(apps, schema_editor):
    StreamSettings = apps.get_model("core", "StreamSettings")
    settings, _ = StreamSettings.objects.get_or_create(pk=1)
    changed = []
    if not settings.youtube_channel_url:
        settings.youtube_channel_url = CHANNEL_URL
        changed.append("youtube_channel_url")
    if not settings.youtube_channel_id:
        settings.youtube_channel_id = CHANNEL_ID
        changed.append("youtube_channel_id")
    if changed:
        settings.save(update_fields=changed)


class Migration(migrations.Migration):
    dependencies = [("core", "0007_stream_url_help")]
    operations = [migrations.RunPython(seed, migrations.RunPython.noop)]
