"""Helpers for turning YouTube links into embeddable player URLs."""

import re
from urllib.parse import parse_qs, urlparse

_VIDEO_ID = re.compile(r"^[A-Za-z0-9_-]{11}$")
_CHANNEL_ID = re.compile(r"^UC[A-Za-z0-9_-]{22}$")


def video_id(url):
    """Return the 11-character video id from any common YouTube link, or None.

    Handles watch?v=, youtu.be/, /live/, /embed/ and /shorts/ links.
    """
    if not url:
        return None

    parsed = urlparse(url.strip())
    host = (parsed.hostname or "").lower().removeprefix("www.").removeprefix("m.")

    candidate = None
    if host == "youtu.be":
        candidate = parsed.path.lstrip("/").split("/")[0]
    elif host in ("youtube.com", "youtube-nocookie.com", "music.youtube.com"):
        if parsed.path == "/watch":
            candidate = parse_qs(parsed.query).get("v", [None])[0]
        else:
            parts = [p for p in parsed.path.split("/") if p]
            if len(parts) >= 2 and parts[0] in ("live", "embed", "shorts", "v"):
                candidate = parts[1]

    if candidate and _VIDEO_ID.match(candidate):
        return candidate
    return None


def is_channel_id(value):
    return bool(value and _CHANNEL_ID.match(value.strip()))


def embed_url_for_video(url):
    vid = video_id(url)
    if not vid:
        return ""
    return f"https://www.youtube-nocookie.com/embed/{vid}?rel=0&modestbranding=1"


def embed_url_for_channel_live(channel_id):
    """Player that shows whatever the channel is streaming live right now."""
    if not is_channel_id(channel_id):
        return ""
    return f"https://www.youtube.com/embed/live_stream?channel={channel_id.strip()}"


def thumbnail_for_video(url):
    vid = video_id(url)
    return f"https://i.ytimg.com/vi/{vid}/hqdefault.jpg" if vid else ""
