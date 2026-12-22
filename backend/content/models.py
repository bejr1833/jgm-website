from django.db import models
from django.utils import timezone


class Programme(models.Model):
    DAYS = [
        ("MON", "Monday"),
        ("TUE", "Tuesday"),
        ("WED", "Wednesday"),
        ("THU", "Thursday"),
        ("FRI", "Friday"),
        ("SAT", "Saturday"),
        ("SUN", "Sunday"),
    ]

    title = models.CharField(max_length=200)
    slug = models.SlugField(unique=True)
    description = models.TextField()
    day = models.CharField(max_length=3, choices=DAYS)
    start_time = models.TimeField()
    end_time = models.TimeField(null=True, blank=True)
    location = models.CharField(max_length=255, blank=True)
    is_active = models.BooleanField(default=True)
    sort_order = models.PositiveIntegerField(default=0)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ["sort_order", "start_time"]

    def __str__(self):
        return self.title


class Ministry(models.Model):
    name = models.CharField(max_length=200)
    slug = models.SlugField(unique=True)
    description = models.TextField()
    image_url = models.URLField(blank=True)
    contact_email = models.EmailField(blank=True)
    is_active = models.BooleanField(default=True)
    sort_order = models.PositiveIntegerField(default=0)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ["sort_order", "name"]
        verbose_name = "Ministry"
        verbose_name_plural = "Ministries"

    def __str__(self):
        return self.name


class Event(models.Model):
    title = models.CharField(max_length=200)
    slug = models.SlugField(unique=True)
    description = models.TextField(blank=True)
    event_date = models.DateTimeField()
    end_date = models.DateTimeField(null=True, blank=True)
    location = models.CharField(max_length=255)
    image_url = models.URLField(
        blank=True,
        help_text="Optional poster link. An uploaded poster is used instead when there is one.",
    )
    # Uploaded poster, kept in the database (Render's disk is wiped on every deploy).
    poster = models.BinaryField(null=True, blank=True, editable=False)
    poster_type = models.CharField(max_length=40, blank=True, editable=False)
    registration_url = models.URLField(blank=True)
    is_published = models.BooleanField(default=False)
    is_featured = models.BooleanField(default=False)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ["event_date"]

    def __str__(self):
        return self.title



class EventService(models.Model):
    """One service of an event, e.g. First service 7:30 AM, Second service 10:30 AM."""

    event = models.ForeignKey(Event, on_delete=models.CASCADE, related_name="services")
    name = models.CharField(max_length=80, blank=True, help_text="e.g. First service")
    start_time = models.TimeField()
    end_time = models.TimeField(null=True, blank=True)

    class Meta:
        ordering = ["start_time"]
        verbose_name = "Service"
        verbose_name_plural = "Services (if the event has more than one)"

    def __str__(self):
        return self.name or self.start_time.strftime("%I:%M %p")


class Update(models.Model):
    """A highlight or news update shown on the homepage."""

    KIND_HIGHLIGHT = "highlight"
    KIND_UPDATE = "update"
    KIND_ANNOUNCEMENT = "announcement"
    KINDS = [
        (KIND_HIGHLIGHT, "Highlight"),
        (KIND_UPDATE, "Update"),
        (KIND_ANNOUNCEMENT, "Announcement"),
    ]

    title = models.CharField(max_length=200)
    kind = models.CharField(max_length=20, choices=KINDS, default=KIND_UPDATE)
    summary = models.TextField(
        max_length=400,
        help_text="One or two sentences shown on the homepage card.",
    )
    video_url = models.URLField(
        blank=True,
        help_text="Optional YouTube link (e.g. a sermon highlight). Its thumbnail is used automatically.",
    )
    image_url = models.URLField(
        blank=True,
        help_text="Optional image link. Used when there is no video.",
    )
    link_url = models.URLField(
        blank=True,
        help_text="Optional 'Read more' link. Defaults to the video when there is one.",
    )
    published_at = models.DateTimeField(
        default=timezone.now,
        help_text="Newest first. A future date keeps it hidden until then.",
    )
    is_published = models.BooleanField(default=True)
    is_pinned = models.BooleanField(
        default=False,
        help_text="Pinned updates always appear first.",
    )
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ["-is_pinned", "-published_at"]
        verbose_name = "Highlight / update"
        verbose_name_plural = "Highlights & updates"

    def __str__(self):
        return self.title
