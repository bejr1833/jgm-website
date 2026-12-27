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
    """Latest videos of the channel, cached for 3 minutes.

    YouTube's feed has outages (it answers 503 for a while): the last good copy
    is then used for up to 12 hours, and [] only when there is none.
    """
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
        cache.set(f"{key}:good", entries, timeout=12 * 3600)
    except Exception as exc:  # network trouble must never break the tracker
        log.warning("YouTube feed unavailable: %s", exc)
        entries = cache.get(f"{key}:good") or []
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


UPCOMING_AHEAD = _td(days=60)
STALE_UPCOMING = _td(hours=2)  # a scheduled stream that never started


def short_title(title):
    """"LIVE: CHRISTMAS WORSHIP SERVICE | క్రిస్మస్ ఆరాధన | 25.12.2026 | 7:30AM | JGM"
    -> "Christmas Worship Service"."""
    text = re.sub(r"^\s*live\s*[:\-|]\s*", "", title or "", flags=re.IGNORECASE)
    first = text.split("|")[0]
    first = _TITLE_TIME.sub("", _TITLE_DATE.sub("", first))
    first = re.sub(r"\s{2,}", " ", first).strip(" -|,.")
    if not first:
        return (title or "").strip()
    letters = [ch for ch in first if ch.isascii() and ch.isalpha()]
    if letters and all(ch.isupper() for ch in letters):
        first = " ".join(w.capitalize() if w.isascii() else w for w in first.split())
    return first


def _item(video_id, title, start=None):
    details = video_details({"video_id": video_id, "title": title})
    details["name"] = short_title(title)
    details["starts_at"] = start.isoformat() if start else None
    return details


def _live_item(video_id, title, start=None):
    details = _item(video_id, title, start)
    details["embed_url"] += "&autoplay=1&mute=1"
    return details


def _is_live_title(title):
    return "live" in (title or "").lower()


def _dedupe(items):
    """Drop duplicate broadcasts (same title and time), keeping the first."""
    seen, out = set(), []
    for item in items:
        key = (item["title"].strip().lower(), item["starts_at"])
        if key not in seen:
            seen.add(key)
            out.append(item)
    return out


def broadcasts_from_titles(entries, now):
    """Live, scheduled and last broadcasts worked out from the titles' date and time."""
    timed = []
    for e in entries:
        start = title_start(e["title"])
        if start:
            timed.append((start, _is_live_title(e["title"]), e["published"], e))

    on_air = [t for t in timed if t[0] - LIVE_BEFORE <= now <= t[0] + LIVE_AFTER]
    live = None
    if on_air:
        # Prefer "LIVE:" titles over uploads; a restarted stream gets a new video
        # with the same title, so take the newest.
        start, _, _, e = max(on_air, key=lambda t: t[:3])
        live = _live_item(e["video_id"], e["title"], start)

    upcoming = [
        _item(e["video_id"], e["title"], start)
        for start, is_live, _, e in sorted(timed, key=lambda t: (t[0], t[2]), reverse=False)
        if is_live and now + LIVE_BEFORE < start <= now + UPCOMING_AHEAD
    ]

    live_id = live["video_id"] if live else None
    past = [t for t in timed if t[1] and t[0] < now and t[3]["video_id"] != live_id
            and not (live and t[0] >= title_start(live["title"]))]
    last = None
    if past:
        start, _, _, e = max(past, key=lambda t: t[:3])
        last = _item(e["video_id"], e["title"], start)
    return {"live": live, "upcoming": _dedupe(upcoming), "last": last}


def _parse_time(value):
    try:
        return _dt.fromisoformat(value.replace("Z", "+00:00")).astimezone(IST)
    except (AttributeError, ValueError):
        return None


def _is_vertical(item):
    """True for a portrait (Shorts-style) video, from the API's player size."""
    player = item.get("player") or {}
    try:
        return int(player.get("embedHeight")) > int(player.get("embedWidth"))
    except (TypeError, ValueError):
        return False


def broadcasts_from_api(entries, api_key, now):
    """Live, scheduled and last broadcasts as the YouTube Data API reports them.

    Returns False when the API could not be asked (the caller then uses the titles).
    """
    ids = [e["video_id"] for e in entries[:15]]
    if not ids:
        return {"live": None, "upcoming": [], "last": None}
    # "player" with maxWidth reports each video's shape (vertical Shorts-style
    # lives come back taller than wide).
    query = urlencode({"part": "snippet,liveStreamingDetails,player", "id": ",".join(ids),
                       "maxWidth": 1280, "key": api_key})
    try:
        with urlopen(Request(API_URL + query, headers={"Accept": "application/json"}), timeout=4) as resp:
            items = _json.loads(resp.read()).get("items", [])
    except Exception as exc:
        log.warning("YouTube API unavailable: %s", exc)
        return False

    live, upcoming, last = [], [], []
    vertical = {i.get("id") for i in items if _is_vertical(i)}
    for i in items:
        snippet, details = i.get("snippet") or {}, i.get("liveStreamingDetails") or {}
        state, title = snippet.get("liveBroadcastContent"), snippet.get("title", "")
        if state == "live":
            live.append((_parse_time(details.get("actualStartTime")), i["id"], title))
        elif state == "upcoming":
            start = _parse_time(details.get("scheduledStartTime"))
            if start and now - STALE_UPCOMING <= start <= now + UPCOMING_AHEAD:
                upcoming.append((start, i["id"], title))
        elif details.get("actualEndTime"):
            last.append((_parse_time(details.get("actualStartTime")), i["id"], title))

    result = {"live": None, "upcoming": [], "last": None}
    if live:
        # Several lives at once (e.g. the main broadcast plus a vertical phone
        # stream): prefer widescreen, then the one that started first.
        start, vid, title = min(live, key=lambda t: (t[1] in vertical, t[0] or now))
        result["live"] = _live_item(vid, title, start)
    result["upcoming"] = _dedupe([_item(vid, title, start) for start, vid, title in sorted(upcoming)])
    if last:
        start, vid, title = max(last, key=lambda t: t[0] or now)
        result["last"] = _item(vid, title, start)
    return result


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
    return _live_item(details["videoId"], _html.unescape(details.get("title") or ""))


def live_from_page(channel_id):
    try:
        req = Request(LIVE_PAGE_URL.format(channel_id), headers=_BROWSER_HEADERS)
        with urlopen(req, timeout=4) as resp:
            return parse_live_page(resp.read().decode("utf-8", "replace"))
    except Exception as exc:
        log.info("YouTube /live page unavailable: %s", exc)
        return None


BROADCASTS_CACHE_KEY = "jgm_youtube_broadcasts"
UPLOADS_URL = "https://www.googleapis.com/youtube/v3/playlistItems?"


def uploads_from_api(channel_id, api_key):
    """Latest videos (scheduled streams included) from the channel's uploads
    list, through the YouTube Data API. None when the API cannot be asked."""
    query = urlencode({
        "part": "snippet,contentDetails",
        "playlistId": "UU" + channel_id[2:],  # every channel's uploads playlist
        "maxResults": 15,
        "key": api_key,
    })
    try:
        with urlopen(Request(UPLOADS_URL + query, headers={"Accept": "application/json"}), timeout=4) as resp:
            items = _json.loads(resp.read()).get("items", [])
    except Exception as exc:
        log.warning("YouTube uploads list unavailable: %s", exc)
        return None
    entries = []
    for i in items:
        vid = (i.get("contentDetails") or {}).get("videoId", "")
        if _VIDEO_ID.match(vid):
            snippet = i.get("snippet") or {}
            entries.append({"video_id": vid, "title": snippet.get("title", ""),
                            "published": snippet.get("publishedAt", "")})
    return entries


def channel_broadcasts(channel_id, now=None):
    """What the channel has on YouTube: {"live", "upcoming", "last"}. Cached 60 s."""
    empty = {"live": None, "upcoming": [], "last": None}
    if not is_channel_id(channel_id):
        return empty
    channel_id = channel_id.strip()
    key = f"{BROADCASTS_CACHE_KEY}:{channel_id}"
    cached = cache.get(key)
    if cached is not None:
        return cached

    now = now or _dt.now(IST)
    api_key = os.getenv("YOUTUBE_API_KEY", "").strip()
    # With a key, list the channel's videos through the API (YouTube's public
    # feed has outages); the feed is the fallback.
    entries = (uploads_from_api(channel_id, api_key) if api_key else None) or channel_feed(channel_id)
    result = False
    if api_key:
        result = broadcasts_from_api(entries, api_key, now)
    if result is False:  # no key, or the API failed
        result = broadcasts_from_titles(entries, now)
        if not result["live"]:
            result["live"] = live_from_page(channel_id)
    cache.set(key, result, timeout=60)
    return result


def channel_live_now(channel_id, now=None):
    """The channel's current live broadcast, or None."""
    return channel_broadcasts(channel_id, now)["live"]


def _broadcast(item, live=False):
    """Public JSON for one YouTube broadcast (live or scheduled)."""
    return {
        "name": item["name"],
        "video_title": item["title"],
        "video_id": item["video_id"],
        "starts_at": item["starts_at"],
        "stream_url": item["watch_url"],
        "embed_url": item["embed_url"],
        "thumbnail_url": item["thumbnail_url"],
        "is_special": live,
    }


def tracker_payload(found, channel_id, channel_url, now):
    """The /api/live-tracker/ answer for what channel_broadcasts found. Also
    written to live.json by live_status.py (the GitHub Actions checker)."""
    live = _broadcast(found["live"], live=True) if found["live"] else None
    upcoming = [
        _broadcast(item) for item in found["upcoming"]
        if not live or item["video_id"] != live["video_id"]
    ]
    last = found["last"]
    return {
        "success": True,
        "timezone": "Asia/Kolkata",
        "status": "live" if live else ("upcoming" if upcoming else "offline"),
        "is_live": bool(live),
        "current_service": live,
        "live_services": [live] if live else [],
        "next_service": upcoming[0] if upcoming else None,
        "upcoming": upcoming,
        "last_service_video": {**last, "date": last["starts_at"]} if last else None,
        "youtube": {
            "channel_url": channel_url,
            "live_embed_url": embed_url_for_channel_live(channel_id),
        },
        "server_time": now.isoformat(),
    }
