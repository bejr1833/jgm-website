
from django.db import models


class ServiceSchedule(models.Model):

    name = models.CharField(
        max_length=100,
        unique=True,
    )

    start_time = models.TimeField()

    end_time = models.TimeField()

    is_live = models.BooleanField(
        default=False,
        help_text="Enable this when this service is actually live.",
    )

    is_active = models.BooleanField(
        default=True,
        help_text="Disable this service if it should not appear in the tracker.",
    )

    is_streamed = models.BooleanField(
        default=True,
        help_text="Untick for services that are in person only (not streamed on YouTube).",
    )

    stream_url = models.URLField(
        blank=True,
        help_text="Usually leave blank: the website finds this service's stream on YouTube by "
                  "itself when the video title has the date and time, e.g. '20.12.2026 | 8AM'. "
                  "Paste a link only to override that.",
    )

    display_order = models.PositiveSmallIntegerField(
        default=0,
    )

    created_at = models.DateTimeField(auto_now_add=True)

    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ["display_order", "start_time"]
        verbose_name = "Service Schedule"
        verbose_name_plural = "Service Schedules"

    def __str__(self):
        return self.name


class StreamSettings(models.Model):
    """One row of site-wide live stream settings (edit it in the admin)."""

    youtube_channel_url = models.URLField(
        blank=True,
        help_text="Your YouTube channel page, e.g. https://www.youtube.com/@yourchannel. "
                  "Used for the 'Watch on YouTube' and 'Subscribe' buttons.",
    )

    youtube_channel_id = models.CharField(
        max_length=24,
        blank=True,
        help_text="Channel ID starting with UC (YouTube Studio → Settings → Channel → Advanced). "
                  "Lets the website show whatever you are streaming live, "
                  "without pasting a new link every Sunday.",
    )

    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        verbose_name = "Live stream settings"
        verbose_name_plural = "Live stream settings"

    def __str__(self):
        return "Live stream settings"

    def save(self, *args, **kwargs):
        self.pk = 1  # keep a single row
        super().save(*args, **kwargs)

    @classmethod
    def load(cls):
        obj, _ = cls.objects.get_or_create(pk=1)
        return obj


# Clear the live tracker cache as soon as the schedule or settings change,
# so "Mark as live" in the admin shows on the website straight away.
from django.core.cache import cache  # noqa: E402
from django.db.models.signals import post_delete, post_save  # noqa: E402
from django.dispatch import receiver  # noqa: E402

LIVE_TRACKER_CACHE_KEY = "jgm_live_tracker"


@receiver([post_save, post_delete], sender=ServiceSchedule)
@receiver([post_save, post_delete], sender=StreamSettings)
def _clear_live_tracker_cache(**kwargs):
    cache.delete(LIVE_TRACKER_CACHE_KEY)
