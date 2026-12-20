
from datetime import datetime, timedelta

from django.core.cache import cache
from django.http import JsonResponse
from django.utils import timezone

from . import youtube
from .models import ServiceSchedule, StreamSettings

from .models import LIVE_TRACKER_CACHE_KEY as CACHE_KEY


def _serialize(service, settings, start=None, video=None):
    """Public JSON for one service, including a ready-to-embed player URL.

    Link priority: a link pasted in the admin, then the service's own stream
    found on the YouTube channel feed, then the channel's live player.
    """
    video = video or {}
    embed_url = (
        youtube.embed_url_for_video(service.stream_url)
        or video.get("embed_url")
        or youtube.embed_url_for_channel_live(settings.youtube_channel_id)
    )
    watch_url = service.stream_url or video.get("watch_url") or settings.youtube_channel_url
    thumbnail = youtube.thumbnail_for_video(service.stream_url) or video.get("thumbnail_url", "")

    data = {
        "id": service.id,
        "name": service.name,
        "start_time": service.start_time.strftime("%H:%M"),
        "end_time": service.end_time.strftime("%H:%M"),
        "stream_url": watch_url,
        "embed_url": embed_url,
        "thumbnail_url": thumbnail,
        "video_title": video.get("title", ""),
    }
    if start is not None:
        data["starts_at"] = start.isoformat()
    return data


def _feed_video(feed, service, start):
    """This service's stream on the channel feed for the given date, if any."""
    if not service.is_streamed:
        return None
    entry = youtube.find_service_video(feed, start.date(), service.start_time)
    return youtube.video_details(entry) if entry else None


def _last_service_video(feed, streamed, sunday, now):
    """Most recent finished Sunday stream (shown until the next is scheduled)."""
    for weeks_back in range(0, 3):
        day = sunday - timedelta(days=7 * weeks_back)
        for service in sorted(streamed, key=lambda s: s.start_time, reverse=True):
            start = timezone.make_aware(datetime.combine(day, service.start_time),
                                        timezone.get_current_timezone())
            if start >= now:
                continue
            video = _feed_video(feed, service, start)
            if video:
                return {**video, "name": service.name, "date": day.isoformat()}
    return None


def _live_now_item(live):
    """A live broadcast that is not one of the scheduled Sunday services."""
    return {
        "id": None,
        "name": live["title"] or "Live now",
        "start_time": "",
        "end_time": "",
        "stream_url": live["watch_url"],
        "embed_url": live["embed_url"],
        "thumbnail_url": live["thumbnail_url"],
        "video_title": live["title"],
        "is_special": True,
    }


def live_tracker(request):
    """
    Returns the current Sunday stream status.

    Statuses:
    - upcoming: A scheduled service has not started.
    - live: The channel is streaming on YouTube right now (any stream,
            scheduled or not), the scheduled service window is active,
            or an administrator has manually marked it live.
    - ended: All Sunday services have finished.
    - unavailable: No services are set up.

    Also returns the full Sunday schedule and the YouTube channel details.
    Cached for 15 seconds.
    """

    cached_data = cache.get(CACHE_KEY)

    if cached_data is not None:
        return JsonResponse(cached_data)

    now = timezone.localtime(timezone.now())
    today = now.date()

    settings = StreamSettings.load()
    feed = youtube.channel_feed(settings.youtube_channel_id)

    services = list(
        ServiceSchedule.objects.filter(
            is_active=True
        ).order_by("display_order", "start_time")
    )

    data = {
        "success": True,
        "timezone": "Asia/Kolkata",
        "status": "unavailable",
        "is_live": False,
        "live_services": [],
        "current_service": None,
        "next_service": None,
        "ended_service": None,
        "schedule": [
            {
                "name": s.name,
                "start_time": s.start_time.strftime("%H:%M"),
                "end_time": s.end_time.strftime("%H:%M"),
                "is_streamed": s.is_streamed,
            }
            for s in sorted(services, key=lambda s: s.start_time)
        ],
        "youtube": {
            "channel_url": settings.youtube_channel_url,
            "live_embed_url": youtube.embed_url_for_channel_live(settings.youtube_channel_id),
        },
        "server_time": now.isoformat(),
        "last_service_video": None,
    }

    # 0. Anything live on the YouTube channel right now (special events too).
    live_now = youtube.channel_live_now(settings.youtube_channel_id)
    if live_now:
        data.update({
            "status": "live",
            "is_live": True,
            "live_services": [_live_now_item(live_now)],
            "current_service": _live_now_item(live_now),
        })

    # Only streamed services go live automatically or count as "next stream";
    # in-person-only services are listed in the schedule but never streamed.
    streamed = [s for s in services if s.is_streamed]

    if not services:
        cache.set(CACHE_KEY, data, timeout=15)
        return JsonResponse(data)

    # Sunday = 6 in Python's weekday() convention.
    days_until_sunday = (6 - today.weekday()) % 7
    sunday = today + timedelta(days=days_until_sunday)

    service_instances = []

    for service in services:
        start_datetime = timezone.make_aware(
            datetime.combine(sunday, service.start_time),
            timezone.get_current_timezone(),
        )

        end_datetime = timezone.make_aware(
            datetime.combine(sunday, service.end_time),
            timezone.get_current_timezone(),
        )

        # Support services that finish after midnight.
        if end_datetime <= start_datetime:
            end_datetime += timedelta(days=1)

        service_instances.append({
            "service": service,
            "start": start_datetime,
            "end": end_datetime,
        })

    # 1. Check whether any service is currently live.
    live_services = [
        _serialize(item["service"], settings, video=_feed_video(feed, item["service"], item["start"]))
        for item in service_instances
        # Manual admin override OR scheduled window of a streamed service.
        if item["service"].is_live
        or (item["service"].is_streamed and item["start"] <= now < item["end"])
    ]

    if live_services:
        if live_now:  # play the broadcast that is actually on air
            live_services[0].update({
                "stream_url": live_now["watch_url"],
                "embed_url": live_now["embed_url"],
                "thumbnail_url": live_now["thumbnail_url"],
                "video_title": live_now["title"],
            })
        data.update({
            "status": "live",
            "is_live": True,
            "live_services": live_services,
            "current_service": live_services[0],
        })

        cache.set(CACHE_KEY, data, timeout=15)
        return JsonResponse(data)

    if live_now:  # an unscheduled stream, e.g. a special event
        cache.set(CACHE_KEY, data, timeout=15)
        return JsonResponse(data)

    # 2. Find the next upcoming service.
    upcoming = [
        item for item in service_instances
        if item["service"].is_streamed and item["start"] > now
    ]

    # If today is Sunday and all services have finished,
    # display the most recently ended service.
    if today.weekday() == 6 and not upcoming:
        ended = [
            item for item in service_instances
            if item["service"].is_streamed and item["end"] <= now
        ]

        if ended:
            last_service = max(ended, key=lambda item: item["end"])

            data.update({
                "status": "ended",
                "ended_service": _serialize(
                    last_service["service"], settings,
                    video=_feed_video(feed, last_service["service"], last_service["start"]),
                ),
            })

    # On other days, or when today's services have finished,
    # calculate the next Sunday's schedule.
    if not upcoming:
        next_sunday = sunday + timedelta(days=7)

        for service in streamed:
            start_datetime = timezone.make_aware(
                datetime.combine(next_sunday, service.start_time),
                timezone.get_current_timezone(),
            )

            upcoming.append({
                "service": service,
                "start": start_datetime,
            })

    if not upcoming:  # nothing is streamed at all
        cache.set(CACHE_KEY, data, timeout=15)
        return JsonResponse(data)

    next_item = min(upcoming, key=lambda item: item["start"])

    if data["status"] != "ended":
        data["status"] = "upcoming"

    data["next_service"] = _serialize(
        next_item["service"], settings, next_item["start"],
        video=_feed_video(feed, next_item["service"], next_item["start"]),
    )
    data["last_service_video"] = _last_service_video(feed, streamed, sunday, now)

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
