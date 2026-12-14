from django.http import JsonResponse
from django.utils import timezone

from core import youtube

from .models import Event, Update


def updates_list(request):
    """Latest published highlights & updates for the homepage."""
    now = timezone.now()
    items = Update.objects.filter(is_published=True, published_at__lte=now)[:6]

    results = []
    for item in items:
        thumbnail = youtube.thumbnail_for_video(item.video_url) or item.image_url
        results.append({
            "id": item.id,
            "kind": item.kind,
            "kind_label": item.get_kind_display(),
            "title": item.title,
            "summary": item.summary,
            "image_url": thumbnail,
            "has_video": bool(youtube.video_id(item.video_url)),
            "link_url": item.link_url or item.video_url,
            "published_at": item.published_at.isoformat(),
            "is_pinned": item.is_pinned,
        })

    return JsonResponse({"success": True, "results": results})


def events_list(request):
    """Published events that have not finished yet, soonest first."""
    now = timezone.now()
    events = [
        e for e in Event.objects.filter(is_published=True).order_by("event_date")
        if (e.end_date or e.event_date) >= now
    ][:20]

    results = [
        {
            "id": e.id,
            "title": e.title,
            "slug": e.slug,
            "description": e.description,
            "event_date": e.event_date.isoformat(),
            "end_date": e.end_date.isoformat() if e.end_date else None,
            "location": e.location,
            "image_url": e.image_url,
            "registration_url": e.registration_url,
            "is_featured": e.is_featured,
        }
        for e in events
    ]

    return JsonResponse({"success": True, "results": results})
