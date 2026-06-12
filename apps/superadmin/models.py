from django.conf import settings
from django.contrib.auth import get_user_model
from django.db import models

from apps.job.models import Company
from core.libs.models import TimeStampModel

User = get_user_model()

STATUS_CHOICES = [
    ("Pending", "Pending"),
    ("Approved", "Approved"),
    ("Rejected", "Rejected"),
]


class CompanyVerificationRequest(TimeStampModel):
    company = models.ForeignKey(
        Company, on_delete=models.CASCADE, related_name="verification_request"
    )
    status = models.CharField(
        max_length=32, choices=STATUS_CHOICES, default=STATUS_CHOICES[0][0]
    )


class UserProfileVerificationRequest(TimeStampModel):
    user = models.ForeignKey(
        User, on_delete=models.CASCADE, related_name="verification_requests"
    )
    status = models.CharField(
        max_length=32, choices=STATUS_CHOICES, default=STATUS_CHOICES[0][0]
    )
    
class ActivityLog(models.Model):
    user = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.CASCADE, blank=True, null=True)
    action = models.CharField(max_length=255, blank=True, null=True)
    model_name = models.CharField(max_length=100, blank=True, null=True)
    object_id = models.IntegerField(blank=True, null=True)
    description = models.TextField(blank=True, null=True)
    date = models.DateField(auto_now_add=True)
    time = models.TimeField(auto_now_add=True)
    
    def __str__(self):
        return f"{self.user} - {self.action} - {self.model_name} -{self.object_id}"
