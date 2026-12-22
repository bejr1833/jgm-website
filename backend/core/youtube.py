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
    """Latest videos of the channel, cached for 3 minutes ([] on failure)."""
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
        cache.set(key, entries, timeout=180)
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
# Christmas services, daily prayer). YouTube refuses most page requests from
# servers ("unusual traffic"), so the channel feed is the reliable source:
#
# 1. With a YouTube Data API key (env YOUTUBE_API_KEY), the latest feed videos
#    are looked up and the one YouTube reports as live is used. Exact.
# 2. Otherwise, the date and time in the stream titles are used: every JGM
#    stream is titled like "LIVE: ... | 20.12.2026 | 4PM | ...". A video counts
#    as live from 15 minutes before that time until 3 hours after it.
# 3. The channel's /live page is tried as well (when YouTube allows it).
# ---------------------------------------------------------------------------

import html as _html  # noqa: E402
import json as _json  # noqa: E402
import os  # noqa: E402
from datetime import datetime as _dt, timedelta as _td  # noqa: E402
from urllib.parse import urlencode  # noqa: E402
from zoneinfo import ZoneInfo  # noqa: E402

IST = ZoneInfo("Asia/Kolkata")
LIVE_PAGE_URL = "https://www.youtube.com/channel/{}/live"
LIVE_CACHE_KEY = "jgm_youtube_live_now"
API_URL = "https://www.googleapis.com/youtube/v3/videos?"
LIVE_BEFORE = _td(minutes=15)
LIVE_AFTER = _td(hours=3)
_BROWSER_HEADERS = {
    "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 "
                  "(KHTML, like Gecko) Chrome/124.0 Safari/537.36",
    "Accept-Language": "en-US,en;q=0.9",
    "Cookie": "CONSENT=YES+1; SOCS=CAI",
}
_TITLE_DATE = re.compile(r"(?<!\d)(\d{1,2})[./-](\d{1,2})[./-](\d{4}|\d{2})(?!\d)")
_TITLE_TIME = re.compile(r"(?<![\d:.])(\d{1,2})(?:[:.](\d{2}))?\s*([AP])\.?\s*M\b", re.IGNORECASE)
_PLAYER = re.compile(r"ytInitialPlayerResponse\s*=\s*")


def title_start(title):
    """When a stream starts, from its title ("| 20.12.2026 | 4PM |"), or None."""
    date_m, time_m = _TITLE_DATE.search(title or ""), _TITLE_TIME.search(title or "")
    if not date_m or not time_m:
        return None
    day, month, year = (int(x) for x in date_m.groups())
    hour, minute = int(time_m.group(1)), int(time_m.group(2) or 0)
    if year < 100:
        year += 2000
    if not 1 <= hour <= 12:
        return None
    hour = hour % 12 + (12 if time_m.group(3).upper() == "P" else 0)
    try:
        return _dt(year, month, day, hour, minute, tzinfo=IST)
    except ValueError:
        return None


def _live_details(video_id, title):
    details = video_details({"video_id": video_id, "title": title})
    details["embed_url"] += "&autoplay=1&mute=1"
    return details


def live_from_titles(entries, now):
    """The stream whose titled start time puts it on air now (newest if several)."""
    on_air = []
    for e in entries:
        start = title_start(e["title"])
        if start and start - LIVE_BEFORE <= now <= start + LIVE_AFTER:
            is_live_title = "live" in e["title"].lower()
            on_air.append((start, is_live_title, e["published"], e))
    if not on_air:
        return None
    # Prefer "LIVE:" titles over uploads; a restarted stream gets a new video
    # with the same title, so take the newest.
    entry = max(on_air, key=lambda item: item[:3])[3]
    return _live_details(entry["video_id"], entry["title"])


def live_from_api(entries, api_key):
    """Ask the YouTube Data API which of the latest videos is live.

    Returns the live video, None when nothing is live, or False when the API
    could not be asked (the caller then falls back to the titles).
    """
    ids = [e["video_id"] for e in entries[:15]]
    if not ids:
        return None
    query = urlencode({"part": "snippet,liveStreamingDetails", "id": ",".join(ids), "key": api_key})
    try:
        with urlopen(Request(API_URL + query, headers={"Accept": "application/json"}), timeout=4) as resp:
            items = _json.loads(resp.read()).get("items", [])
    except Exception as exc:
        log.warning("YouTube API unavailable: %s", exc)
        return False
    live = [i for i in items if i.get("snippet", {}).get("liveBroadcastContent") == "live"]
    if not live:
        return None
    best = max(live, key=lambda i: i.get("liveStreamingDetails", {}).get("actualStartTime", ""))
    return _live_details(best["id"], best["snippet"].get("title", ""))


def parse_live_page(page):
    """The broadcast on the channel's /live page, if it is on air now."""
    m = _PLAYER.search(page or "")
    if not m:
        return None
    try:
        player, _ = _json.JSONDecoder().raw_decode(page, m.end())
    except ValueError:
        return None
    details = player.get("videoDetails") or {}
    status = (player.get("playabilityStatus") or {}).get("status")
    broadcast = ((player.get("microformat") or {}).get("playerMicroformatRenderer") or {}) \
        .get("liveBroadcastDetails") or {}
    is_live = (details.get("isLive") is True and status == "OK") or broadcast.get("isLiveNow") is True
    if not is_live or details.get("isUpcoming") or not _VIDEO_ID.match(details.get("videoId") or ""):
        return None
    return _live_details(details["videoId"], _html.unescape(details.get("title") or ""))


def live_from_page(channel_id):
    try:
        req = Request(LIVE_PAGE_URL.format(channel_id), headers=_BROWSER_HEADERS)
        with urlopen(req, timeout=4) as resp:
            return parse_live_page(resp.read().decode("utf-8", "replace"))
    except Exception as exc:
        log.info("YouTube /live page unavailable: %s", exc)
        return None


def channel_live_now(channel_id, now=None):
    """The channel's current live broadcast, or None. Cached for 60 seconds."""
    if not is_channel_id(channel_id):
        return None
    channel_id = channel_id.strip()
    key = f"{LIVE_CACHE_KEY}:{channel_id}"
    cached = cache.get(key)
    if cached is not None:
        return cached or None  # {} means "checked: not live"

    now = now or _dt.now(IST)
    entries = channel_feed(channel_id)
    live = False
    api_key = os.getenv("YOUTUBE_API_KEY", "").strip()
    if api_key:
        live = live_from_api(entries, api_key)
    if live is False:  # no key, or the API failed
        live = live_from_titles(entries, now) or live_from_page(channel_id)
    cache.set(key, live or {}, timeout=60)
    return live or None
