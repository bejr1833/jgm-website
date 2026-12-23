from django.db import models


class PrayerRequest(models.Model):

    STATUS_CHOICES = [
        ("NEW", "New"),
        ("REVIEWING", "Reviewing"),
        ("PRAYED", "Prayed For"),
        ("COMPLETED", "Completed"),
    ]

    full_name = models.CharField(max_length=150)
    email = models.EmailField(blank=True)
    phone = models.CharField(max_length=20, blank=True)

    request_text = models.TextField()

    is_confidential = models.BooleanField(default=True)

    status = models.CharField(
        max_length=20,
        choices=STATUS_CHOICES,
        default="NEW"
    )

    in_sheet = models.BooleanField(
        "in Google Sheet",
        default=False,
        help_text="Ticked once the request is copied to the sheet. Unticked ones are sent again automatically.",
    )

    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ["-created_at"]
        verbose_name = "Prayer Request"
        verbose_name_plural = "Prayer Requests"

    def __str__(self):
        return f"{self.full_name} - {self.get_status_display()}"

class Question(models.Model):
    name = models.CharField(max_length=150)
    email = models.EmailField()
    message = models.TextField()

    in_sheet = models.BooleanField(
        "in Google Sheet",
        default=False,
        help_text="Ticked once the question is copied to the sheet. Unticked ones are sent again automatically.",
    )

    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ["-created_at"]
        verbose_name = "Question"
        verbose_name_plural = "Questions"

    def __str__(self):
        return f"{self.name} - {self.email}"

