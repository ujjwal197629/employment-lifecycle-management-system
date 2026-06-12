from typing import Any
from django.contrib import admin

from .models import Interview

# Register your models here.


@admin.register(Interview)
class InterviewAdmin(admin.ModelAdmin):
    list_display = ["id", "application", "interview_date"]

    def save_model(self, request: Any, obj: Any, form: Any, change: Any) -> None:
        # import ipdb; ipdb.set_trace()
        if obj.status == "Passed":
            job_application_stage = obj.application.application_stage
            if job_application_stage.current_stage == "Interview":
                job_application_stage.current_stage = "Medical"
                job_application_stage.save()
        return super().save_model(request, obj, form, change)
