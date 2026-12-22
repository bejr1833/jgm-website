from django.http import Http404, HttpResponse, JsonResponse
from django.db.models import BooleanField, ExpressionWrapper, Q
from django.urls import reverse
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


def _poster_url(request, event):
    """The uploaded poster's address, else the pasted poster link."""
    has_poster = getattr(event, "has_poster", None)
    if has_poster if has_poster is not None else event.poster:
        path = reverse("event-poster", args=[event.pk])
        return request.build_absolute_uri(f"{path}?v={int(event.updated_at.timestamp())}")
    return event.image_url


def event_poster(request, pk):
    """Serve an uploaded event poster (stored in the database)."""
    event = Event.objects.filter(pk=pk).exclude(poster=None).only("poster", "poster_type").first()
    if not event or not event.poster:
        raise Http404("No poster")
    response = HttpResponse(bytes(event.poster), content_type=event.poster_type or "image/webp")
    response["Cache-Control"] = "public, max-age=604800"
    response["Cross-Origin-Resource-Policy"] = "cross-origin"
    return response


def events_list(request):
    """Published events that have not finished yet, soonest first."""
    now = timezone.now()
    events = [
        e for e in Event.objects.filter(is_published=True).defer("poster")
        .annotate(has_poster=ExpressionWrapper(Q(poster__isnull=False), output_field=BooleanField()))
        .prefetch_related("services")
        .order_by("event_date")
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
            "image_url": _poster_url(request, e),
            "registration_url": e.registration_url,
            "is_featured": e.is_featured,
            "services": [
                {
                    "name": sv.name,
                    "start_time": sv.start_time.strftime("%H:%M"),
                    "end_time": sv.end_time.strftime("%H:%M") if sv.end_time else None,
                }
                for sv in e.services.all()
            ],
        }
        for e in events
    ]

    return JsonResponse({"success": True, "results": results})
