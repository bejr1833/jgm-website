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


# ---------------------------------------------------------------------------
# Channel feed: finds each Sunday service's YouTube stream automatically.
#
# YouTube's public channel feed lists the latest ~15 videos, including live
# streams that have been scheduled but not started yet. Service titles carry
# the date and time, e.g. "... ఆదివారం ఆరాధన | 13.12.2026 | 8AM | JGM",
# so each service is matched by its Sunday date and start time. No API key.
# ---------------------------------------------------------------------------

import logging  # noqa: E402
import xml.etree.ElementTree as ET  # noqa: E402
from urllib.request import Request, urlopen  # noqa: E402

from django.core.cache import cache  # noqa: E402

log = logging.getLogger(__name__)

FEED_URL = "https://www.youtube.com/feeds/videos.xml?channel_id={}"
FEED_CACHE_KEY = "jgm_youtube_feed"
_NS = {
    "atom": "http://www.w3.org/2005/Atom",
    "yt": "http://www.youtube.com/xml/schemas/2015",
}


def _parse_feed(xml_bytes):
    root = ET.fromstring(xml_bytes)
    entries = []
    for entry in root.findall("atom:entry", _NS):
        vid = entry.findtext("yt:videoId", default="", namespaces=_NS)
        if not _VIDEO_ID.match(vid or ""):
            continue
        entries.append({
            "video_id": vid,
            "title": entry.findtext("atom:title", default="", namespaces=_NS),
            "published": entry.findtext("atom:published", default="", namespaces=_NS),
        })
    return entries


def channel_feed(channel_id):
    """Latest videos of the channel, cached for 10 minutes ([] on failure)."""
    if not is_channel_id(channel_id):
        return []
    key = f"{FEED_CACHE_KEY}:{channel_id.strip()}"
    cached = cache.get(key)
    if cached is not None:
        return cached
    try:
        req = Request(FEED_URL.format(channel_id.strip()),
                      headers={"User-Agent": "Mozilla/5.0 (compatible; JGM website)"})
        with urlopen(req, timeout=6) as resp:
            entries = _parse_feed(resp.read())
        cache.set(key, entries, timeout=600)
    except Exception as exc:  # network trouble must never break the tracker
        log.warning("YouTube feed unavailable: %s", exc)
        entries = []
        cache.set(key, entries, timeout=120)
    return entries


def _time_pattern(start_time):
    """8:00 -> matches '8AM', '8 AM', '8:00 AM', '08.00am' (not '18AM')."""
    hour = start_time.hour % 12 or 12
    suffix = "AM" if start_time.hour < 12 else "PM"
    minutes = f"(?:[:.]{start_time.minute:02d})?" if start_time.minute == 0 else f"[:.]{start_time.minute:02d}"
    return re.compile(rf"(?<!\d)0?{hour}{minutes}\s*{suffix}\b", re.IGNORECASE)


def _date_pattern(day):
    """Matches 13.12.2026, 13-12-2026, 13/12/2026, 13.12.26."""
    return re.compile(
        rf"(?<!\d)0?{day.day}[./-]0?{day.month}[./-](?:{day.year}|{day.year % 100:02d})(?!\d)"
    )


def find_service_video(entries, day, start_time):
    """The newest feed video whose title names this date and start time."""
    date_re, time_re = _date_pattern(day), _time_pattern(start_time)
    matches = [e for e in entries if date_re.search(e["title"]) and time_re.search(e["title"])]
    if not matches:
        return None
    return max(matches, key=lambda e: e["published"])


def video_details(entry):
    """Public fields for a matched feed video."""
    vid = entry["video_id"]
    return {
        "video_id": vid,
        "title": entry["title"],
        "watch_url": f"https://www.youtube.com/watch?v={vid}",
        "embed_url": f"https://www.youtube-nocookie.com/embed/{vid}?rel=0&modestbranding=1",
        "thumbnail_url": f"https://i.ytimg.com/vi/{vid}/hqdefault.jpg",
    }


# ---------------------------------------------------------------------------
# Live right now: any stream on the channel, scheduled or not (special events,
# Christmas services, prayer meetings). The channel's /live page points at the
# current broadcast while one is running. No API key.
# ---------------------------------------------------------------------------

import html as _html  # noqa: E402

LIVE_PAGE_URL = "https://www.youtube.com/channel/{}/live"
LIVE_CACHE_KEY = "jgm_youtube_live_now"
_CANONICAL = re.compile(r'<link rel="canonical" href="https://www\.youtube\.com/watch\?v=([A-Za-z0-9_-]{11})"')
_LIVE_FLAG = re.compile(r'"isLiveNow"\s*:\s*true|"isLive"\s*:\s*true')
_UPCOMING_FLAG = re.compile(r'"isUpcoming"\s*:\s*true')
_TITLE = re.compile(r'<meta name="title" content="([^"]*)"')


def parse_live_page(page):
    """Video details if the /live page shows a broadcast that is on air now."""
    match = _CANONICAL.search(page or "")
    if not match or not _LIVE_FLAG.search(page) or _UPCOMING_FLAG.search(page):
        return None
    title = _TITLE.search(page)
    details = video_details({
        "video_id": match.group(1),
        "title": _html.unescape(title.group(1)) if title else "",
    })
    details["embed_url"] += "&autoplay=1&mute=1"
    return details


def channel_live_now(channel_id):
    """The channel's current live broadcast, or None. Cached for 60 seconds."""
    if not is_channel_id(channel_id):
        return None
    key = f"{LIVE_CACHE_KEY}:{channel_id.strip()}"
    cached = cache.get(key)
    if cached is not None:
        return cached or None  # {} means "checked: not live"
    try:
        req = Request(LIVE_PAGE_URL.format(channel_id.strip()), headers={
            "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 "
                          "(KHTML, like Gecko) Chrome/124.0 Safari/537.36",
            "Accept-Language": "en-US,en;q=0.9",
            "Cookie": "CONSENT=YES+1; SOCS=CAI",
        })
        with urlopen(req, timeout=6) as resp:
            live = parse_live_page(resp.read().decode("utf-8", "replace"))
    except Exception as exc:  # network trouble must never break the tracker
        log.warning("YouTube live check unavailable: %s", exc)
        live = None
    cache.set(key, live or {}, timeout=60)
    return live
