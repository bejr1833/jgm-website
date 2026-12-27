"""
WSGI config for config project.

It exposes the WSGI callable as a module-level variable named ``application``.

For more information on this file, see
https://docs.djangoproject.com/en/5.2/howto/deployment/wsgi/
"""

import os

from django.core.wsgi import get_wsgi_application

os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'config.settings')

application = get_wsgi_application()
app = application  # the name Vercel's Python runtime looks for

# On every start, send prayer requests that have not reached the Google Sheet yet
from submissions import followup  # noqa: E402  (needs Django to be set up first)

# Catch up on prayer requests not yet copied to the sheet (not on Vercel,
# where it would hold up the first request; the next submission catches up).
if os.getenv("VERCEL") != "1":
    followup.start()
# On Vercel the database is set up on the first real request instead
# (config.startup.StartupMiddleware), so health checks don't wake it.
