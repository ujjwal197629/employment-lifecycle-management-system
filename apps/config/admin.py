from django.contrib import admin
from solo.admin import SingletonModelAdmin

from .models import AppConfiguration, Page


@admin.register(AppConfiguration)
class AppConfigurationAdmin(SingletonModelAdmin):
    pass


@admin.register(Page)
class PageAdmin(admin.ModelAdmin):
    prepopulated_fields = {"slug": ("title",)}
