"""Christmas 2026 uses the wide (1600x900) poster, like Watch Night and New Year."""
from django.db import migrations

BASE = "https://jgm.church/assets/img/events/"


def swap(old, new):
    def run(apps, schema_editor):
        # Only touches the poster set by 0008; one chosen in the admin since is kept.
        apps.get_model("content", "Event").objects.filter(image_url=BASE + old).update(image_url=BASE + new)
    return run


class Migration(migrations.Migration):
    dependencies = [("content", "0008_new_posters_and_new_year_2027")]
    operations = [migrations.RunPython(swap("christmas-2026.webp", "christmas-2026-wide.webp"),
                                       swap("christmas-2026-wide.webp", "christmas-2026.webp"))]
