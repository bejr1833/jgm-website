"""Write the homepage live-tracker JSON without the web server.

Run by .github/workflows/live-status.yml every few minutes; the homepage reads
the result when the backend on Render is asleep or down. Uses the same YouTube
code as /api/live-tracker/ (YOUTUBE_API_KEY if set, else the channel feed).

    python live_status.py out/live.json
"""
import json
import os
import sys
from datetime import datetime
from pathlib import Path

import django
from django.conf import settings

sys.path.insert(0, str(Path(__file__).resolve().parent))
settings.configure(CACHES={"default": {"BACKEND": "django.core.cache.backends.locmem.LocMemCache"}})
django.setup()

from core import youtube  # noqa: E402

CHANNEL_ID = os.getenv("YOUTUBE_CHANNEL_ID", "UC3Luqv5blbhS7QtIDxNDSaA")
CHANNEL_URL = os.getenv("YOUTUBE_CHANNEL_URL", "https://www.youtube.com/@jgmpgc")


def main(out):
    now = datetime.now(youtube.IST)
    found = youtube.channel_broadcasts(CHANNEL_ID, now)
    data = youtube.tracker_payload(found, CHANNEL_ID, CHANNEL_URL, now)
    data["source"] = "github-actions"
    Path(out).parent.mkdir(parents=True, exist_ok=True)
    Path(out).write_text(json.dumps(data, ensure_ascii=False, indent=1))
    print(data["status"], (data["current_service"] or data["next_service"] or {}).get("name", ""),
          len(data["upcoming"]), "upcoming")


if __name__ == "__main__":
    main(sys.argv[1] if len(sys.argv) > 1 else "live.json")
