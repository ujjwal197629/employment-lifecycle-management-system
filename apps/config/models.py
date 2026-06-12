from django.db import models
from solo.models import SingletonModel
from core.libs.models import TimeStampModel
from django_ckeditor_5.fields import CKEditor5Field


class AppConfiguration(SingletonModel):
    app_name = models.CharField(max_length=255, blank=True, null=True)
    logo = models.ImageField(upload_to="images/logo/", blank=True, null=True)
    current_version = models.CharField(max_length=16, blank=True, null=True)
    file = models.FileField(upload_to="files/installers/", blank=True, null=True)
    app_url = models.URLField(blank=True, null=True)

    def __str__(self) -> str:
        return "App Configuration"


class Page(TimeStampModel):
    title = models.CharField(max_length=255)
    slug = models.SlugField(unique=True)
    description = CKEditor5Field("Text", config_name="extends")

    def __str__(self) -> str:
        return self.title
