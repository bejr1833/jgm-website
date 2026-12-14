
from datetime import datetime, timedelta

from django.core.cache import cache
from django.http import JsonResponse
from django.utils import timezone

from .models import ServiceSchedule


def live_tracker(request):
    """
    Returns the current Sunday stream status.

    Statuses:
    - upcoming: A scheduled service has not started.
    - live: The scheduled service window is active,
            or an administrator has manually marked it live.
    - ended: All Sunday services have finished.

    Cached in Redis for 15 seconds.
    """

    cache_key = "jgm_live_tracker"

    cached_data = cache.get(cache_key)

    if cached_data is not None:
        return JsonResponse(cached_data)

    now = timezone.localtime(timezone.now())
    today = now.date()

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
        "server_time": now.isoformat(),
    }

    if not services:
        cache.set(cache_key, data, timeout=15)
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
    live_services = []

    for item in service_instances:
        service = item["service"]

        scheduled_live = (
            item["start"] <= now < item["end"]
        )

        # Manual admin override OR scheduled live window.
        if service.is_live or scheduled_live:
            live_services.append({
                "id": service.id,
                "name": service.name,
                "start_time": service.start_time.strftime("%H:%M"),
                "end_time": service.end_time.strftime("%H:%M"),
                "stream_url": service.stream_url,
            })

    if live_services:
        data.update({
            "status": "live",
            "is_live": True,
            "live_services": live_services,
            "current_service": live_services[0],
        })

        cache.set(cache_key, data, timeout=15)
        return JsonResponse(data)

    # 2. Find the next upcoming service.
    upcoming = [
        item for item in service_instances
        if item["start"] > now
    ]

    # If today is Sunday and all services have finished,
    # display the most recently ended service.
    if today.weekday() == 6 and not upcoming:
        ended = [
            item for item in service_instances
            if item["end"] <= now
        ]

        if ended:
            last_service = max(
                ended,
                key=lambda item: item["end"],
            )

            service = last_service["service"]

            data.update({
                "status": "ended",
                "ended_service": {
                    "id": service.id,
                    "name": service.name,
                    "start_time": service.start_time.strftime("%H:%M"),
                    "end_time": service.end_time.strftime("%H:%M"),
                    "stream_url": service.stream_url,
                },
            })

            cache.set(cache_key, data, timeout=15)
            return JsonResponse(data)

    # On other days, or when today's services have finished,
    # calculate the next Sunday's schedule.
    if not upcoming:
        next_sunday = sunday + timedelta(days=7)

        for service in services:
            start_datetime = timezone.make_aware(
                datetime.combine(next_sunday, service.start_time),
                timezone.get_current_timezone(),
            )

            upcoming.append({
                "service": service,
                "start": start_datetime,
            })

    next_item = min(
        upcoming,
        key=lambda item: item["start"],
    )

    next_service = next_item["service"]

    data.update({
        "status": "upcoming",
        "next_service": {
            "id": next_service.id,
            "name": next_service.name,
            "start_time": next_service.start_time.strftime("%H:%M"),
            "end_time": next_service.end_time.strftime("%H:%M"),
            "starts_at": next_item["start"].isoformat(),
            "stream_url": next_service.stream_url,
        },
    })

    cache.set(cache_key, data, timeout=15)

    return JsonResponse(data)
