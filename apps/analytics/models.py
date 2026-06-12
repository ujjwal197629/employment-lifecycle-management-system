from django.db import models
from django.contrib.auth import get_user_model

from apps.job.models import Job

User = get_user_model()


class JobView(models.Model):
    job = models.ForeignKey(
        Job, on_delete=models.SET_NULL, null=True, related_name="views"
    )
    user_id = models.UUIDField(blank=True, null=True)
    anonymous_view = models.BooleanField(default=False)
    date = models.DateTimeField(auto_now=True)

    @classmethod
    def create(cls, user, job):
        anonymous_view = False
        if not user.id:
            user_id = None
            anonymous_view = True
        else:
            user_id = user.id
        cls.objects.create(user_id=user_id, job=job, anonymous_view=anonymous_view)
