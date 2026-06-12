from django.contrib import admin

from .models import JobView


# @admin.register(JobView)
class JobViewAdmin(admin.ModelAdmin):
    list_display = ["date", "job", "user_id", "anonymous_view"]
