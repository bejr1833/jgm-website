"""Database set-up for the backend on Vercel.

Vercel has no release step, so the first real request a new instance serves
brings the database up to date: one quick query compares the migrations on
disk with those applied, and only if some are missing does it run migrate.
It also creates the first admin account from DJANGO_SUPERUSER_* settings.

/api/health/ (UptimeRobot) skips this, so the monitor keeps the backend warm
without waking the database (Neon's free plan counts database compute hours).
Problems are logged, never raised.
"""

import logging
import os
from pathlib import Path

log = logging.getLogger(__name__)

_prepared = False
SKIP_PATHS = ("/api/health/", "/static/", "/favicon.ico")


def pending_migrations():
    """Migrations on disk that the database has not applied (full check)."""
    from django.db import DEFAULT_DB_ALIAS, connections
    from django.db.migrations.executor import MigrationExecutor

    executor = MigrationExecutor(connections[DEFAULT_DB_ALIAS])
    return executor.migration_plan(executor.loader.graph.leaf_nodes())


def migrations_on_disk():
    from django.apps import apps

    found = set()
    for app in apps.get_app_configs():
        folder = Path(app.path) / "migrations"
        if folder.is_dir():
            found.update((app.label, f.stem) for f in folder.glob("[0-9]*.py"))
    return found


def needs_migrate():
    """Quick check: one query instead of loading the whole migration graph."""
    from django.db import DatabaseError, connection

    try:
        with connection.cursor() as cursor:
            cursor.execute("SELECT app, name FROM django_migrations")
            applied = set(cursor.fetchall())
    except DatabaseError:
        return True  # fresh database: no migrations table yet
    return bool(migrations_on_disk() - applied)


def prepare_database():
    from django.core.management import call_command

    try:
        if needs_migrate():
            log.warning("Applying database migrations")
            call_command("migrate", interactive=False, verbosity=1)
        if os.getenv("DJANGO_SUPERUSER_USERNAME") and os.getenv("DJANGO_SUPERUSER_PASSWORD"):
            call_command("ensure_admin")
    except Exception:
        log.exception("Database set-up failed")


class StartupMiddleware:
    """Runs prepare_database once per instance, on its first real request
    (only on Vercel)."""

    def __init__(self, get_response):
        self.get_response = get_response
        self.enabled = os.getenv("VERCEL") == "1"

    def __call__(self, request):
        global _prepared
        if self.enabled and not _prepared and not request.path.startswith(SKIP_PATHS):
            _prepared = True
            prepare_database()
        return self.get_response(request)
