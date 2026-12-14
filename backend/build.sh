#!/usr/bin/env bash
set -o errexit

pip install -r requirements.txt
python manage.py check
python manage.py collectstatic --noinput
python manage.py migrate --noinput
# Creates the admin account once, from DJANGO_SUPERUSER_* settings in Render
python manage.py ensure_admin
