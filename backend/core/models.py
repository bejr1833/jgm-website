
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

    stream_url = models.URLField(
        blank=True,
        help_text="Link to the live stream for this service.",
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
