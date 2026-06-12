from django.conf import settings
from django.db import models

# from apps.job.models import JobApplication
from core.libs.models import TimeStampModel


class Interview(TimeStampModel):
    INTERVIEW_TYPE_CHOICES = [("Online", "Online"), ("Offline", "Offline")]

    application = models.OneToOneField(
        "job.JobApplication", on_delete=models.CASCADE, related_name="interview"
    )
    company = models.ForeignKey("job.Company", on_delete=models.CASCADE, related_name="interviews", null=True)
    message = models.TextField(null=True, blank=True)
    interview_date = models.DateField(null=True, blank=True)
    interview_time = models.TimeField(null=True, blank=True)
    interview_type = models.CharField(
        max_length=255, choices=INTERVIEW_TYPE_CHOICES, default="Offline"
    )
    location = models.CharField(max_length=255, null=True, blank=True)
    phone_number = models.CharField(max_length=255, null=True, blank=True)
    email = models.EmailField(null=True, blank=True)
    link = models.CharField(max_length=1000, null=True, blank=True)
    scheduled_by = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        related_name="scheduled_interviews",
        blank=True,
        null=True,
    )
    status = models.CharField(
        max_length=255,
        choices=[
            ("Scheduled", "Scheduled"),
            ("Passed", "Passed"),
            ("Failed", "Failed"),
        ],
        default="Scheduled",
    )
    order =  models.PositiveIntegerField( blank=True, null=True)