import os

from django.contrib.auth import get_user_model
from django.core.management.base import BaseCommand


class Command(BaseCommand):
    """Create the first admin account from environment variables, once.

    Reads DJANGO_SUPERUSER_USERNAME, DJANGO_SUPERUSER_PASSWORD and
    (optionally) DJANGO_SUPERUSER_EMAIL. Does nothing if they are not set
    or if that user already exists, so an existing password is never reset,
    unless DJANGO_SUPERUSER_RESET_PASSWORD=1: then the existing user's
    password is set to DJANGO_SUPERUSER_PASSWORD (and the account is made an
    active superuser). Remove that setting once you have signed in.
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
        user = User.objects.filter(username=username).first()
        if user:
            if os.getenv("DJANGO_SUPERUSER_RESET_PASSWORD", "").strip() == "1":
                if not user.check_password(password) or not (user.is_active and user.is_staff and user.is_superuser):
                    user.set_password(password)
                    user.is_active = user.is_staff = user.is_superuser = True
                    user.save()
                    self.stdout.write(self.style.SUCCESS(f"ensure_admin: reset the password of '{username}'."))
                return
            self.stdout.write(f"ensure_admin: user '{username}' already exists, leaving it unchanged.")
            return

        User.objects.create_superuser(username=username, email=email, password=password)
        self.stdout.write(self.style.SUCCESS(f"ensure_admin: created admin user '{username}'."))
