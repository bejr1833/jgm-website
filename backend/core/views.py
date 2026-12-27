
from datetime import datetime, timedelta

from django.core.cache import cache
from django.http import JsonResponse
from django.utils import timezone

from . import youtube
from .models import ServiceSchedule, StreamSettings

from .models import LIVE_TRACKER_CACHE_KEY as CACHE_KEY


def _feed_video(feed, service, start):
    """This service's stream on the channel feed for the given date, if any."""
    if not service.is_streamed:
        return None
    entry = youtube.find_service_video(feed, start.date(), service.start_time)
    return youtube.video_details(entry) if entry else None


def live_tracker(request):
    """
    What is live or scheduled on the JGM YouTube channel, for the homepage
    live section. Follows YouTube, not a fixed weekly timetable: anything
    scheduled on the channel shows up with a countdown, and plays here once
    it goes live.

    Statuses:
    - live: the channel is streaming now (current_service has the player).
    - upcoming: nothing live, but a stream is scheduled (next_service).
    - offline: nothing live or scheduled (last_service_video, if any).

    Cached for 15 seconds.
    """
    cached_data = cache.get(CACHE_KEY)
    if cached_data is not None:
        return JsonResponse(cached_data)

    now = timezone.localtime(timezone.now())
    settings = StreamSettings.load()
    found = youtube.channel_broadcasts(settings.youtube_channel_id)
    data = youtube.tracker_payload(found, settings.youtube_channel_id,
                                   settings.youtube_channel_url, now)

    cache.set(CACHE_KEY, data, timeout=15)
    return JsonResponse(data)


def recent_services(request):
    """
    The latest finished Sunday service streams on YouTube (newest first),
    for the homepage's "Missed Sunday service? Watch it" cards.
    Found from the channel feed by the date and time in each video title.
    """
    settings = StreamSettings.load()
    feed = youtube.channel_feed(settings.youtube_channel_id)
    now = timezone.localtime(timezone.now())
    today = now.date()
    sunday = today - timedelta(days=(today.weekday() + 1) % 7)  # this or last Sunday

    streamed = ServiceSchedule.objects.filter(is_active=True, is_streamed=True)
    results = []
    # Only the most recent Sunday that has finished services: once this Sunday's
    # streams are on YouTube they replace last Sunday's.
    for weeks_back in range(0, 4):
        day = sunday - timedelta(days=7 * weeks_back)
        for service in sorted(streamed, key=lambda s: s.start_time, reverse=True):
            start = timezone.make_aware(datetime.combine(day, service.start_time),
                                        timezone.get_current_timezone())
            if start >= now:
                continue
            video = _feed_video(feed, service, start)
            if video:
                results.append({**video, "name": service.name, "date": day.isoformat()})
        if results:
            break

    response = JsonResponse({"results": results})
    response["Cache-Control"] = "public, max-age=300"
    return response
