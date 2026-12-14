
from datetime import datetime, timedelta

from django.core.cache import cache
from django.http import JsonResponse
from django.utils import timezone

from . import youtube
from .models import ServiceSchedule, StreamSettings

from .models import LIVE_TRACKER_CACHE_KEY as CACHE_KEY


def _serialize(service, settings, start=None):
    """Public JSON for one service, including a ready-to-embed player URL."""
    embed_url = (
        youtube.embed_url_for_video(service.stream_url)
        or youtube.embed_url_for_channel_live(settings.youtube_channel_id)
    )
    watch_url = service.stream_url or settings.youtube_channel_url

    data = {
        "id": service.id,
        "name": service.name,
        "start_time": service.start_time.strftime("%H:%M"),
        "end_time": service.end_time.strftime("%H:%M"),
        "stream_url": watch_url,
        "embed_url": embed_url,
    }
    if start is not None:
        data["starts_at"] = start.isoformat()
    return data


def live_tracker(request):
    """
    Returns the current Sunday stream status.

    Statuses:
    - upcoming: A scheduled service has not started.
    - live: The scheduled service window is active,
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
    }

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
        _serialize(item["service"], settings)
        for item in service_instances
        # Manual admin override OR scheduled window of a streamed service.
        if item["service"].is_live
        or (item["service"].is_streamed and item["start"] <= now < item["end"])
    ]

    if live_services:
        data.update({
            "status": "live",
            "is_live": True,
            "live_services": live_services,
            "current_service": live_services[0],
        })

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
                "ended_service": _serialize(last_service["service"], settings),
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

    data["next_service"] = _serialize(next_item["service"], settings, next_item["start"])

    cache.set(CACHE_KEY, data, timeout=15)

    return JsonResponse(data)
