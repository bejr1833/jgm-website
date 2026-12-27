"""Creates the cache table when the database cache is in use (on Vercel).
Does nothing where another cache is configured."""

from django.core.management import call_command
from django.db import migrations


def create_cache_table(apps, schema_editor):
    call_command("createcachetable", database=schema_editor.connection.alias)


class Migration(migrations.Migration):
    dependencies = [("core", "0008_seed_jgm_channel")]
    operations = [migrations.RunPython(create_cache_table, migrations.RunPython.noop)]
