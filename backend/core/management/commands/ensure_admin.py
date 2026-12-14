import os

from django.contrib.auth import get_user_model
from django.core.management.base import BaseCommand


class Command(BaseCommand):
    """Create the first admin account from environment variables, once.

    Reads DJANGO_SUPERUSER_USERNAME, DJANGO_SUPERUSER_PASSWORD and
    (optionally) DJANGO_SUPERUSER_EMAIL. Does nothing if they are not set
    or if that user already exists, so an existing password is never reset.
    """

    help = "Create the admin user from DJANGO_SUPERUSER_* variables if it does not exist."

    def handle(self, *args, **options):
        username = os.getenv("DJANGO_SUPERUSER_USERNAME", "").strip()
        password = os.getenv("DJANGO_SUPERUSER_PASSWORD", "")
        email = os.getenv("DJANGO_SUPERUSER_EMAIL", "").strip()

        if not username or not password:
            self.stdout.write("ensure_admin: DJANGO_SUPERUSER_USERNAME/PASSWORD not set, skipping.")
            return

        User = get_user_model()
        if User.objects.filter(username=username).exists():
            self.stdout.write(f"ensure_admin: user '{username}' already exists, leaving it unchanged.")
            return

        User.objects.create_superuser(username=username, email=email, password=password)
        self.stdout.write(self.style.SUCCESS(f"ensure_admin: created admin user '{username}'."))
