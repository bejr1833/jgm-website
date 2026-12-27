"""Database set-up when the backend starts on Vercel.

Vercel has no release step, so each new instance brings the database up to
date itself: it applies any migrations not yet applied (a quick check when
there are none) and creates the first admin account from the
DJANGO_SUPERUSER_* settings, once. Problems are logged, never raised, so a
database hiccup can't stop the site from answering.
"""

import logging

log = logging.getLogger(__name__)


def pending_migrations():
    from django.db import DEFAULT_DB_ALIAS, connections
    from django.db.migrations.executor import MigrationExecutor

    executor = MigrationExecutor(connections[DEFAULT_DB_ALIAS])
    return executor.migration_plan(executor.loader.graph.leaf_nodes())


def prepare_database():
    from django.core.management import call_command
    from django.db import connection

    try:
        plan = pending_migrations()
        if plan:
            log.warning("Applying %s database migration(s)", len(plan))
            call_command("migrate", interactive=False, verbosity=1)
        call_command("ensure_admin")
    except Exception:
        log.exception("Database set-up on start failed")
    finally:
        connection.close()
