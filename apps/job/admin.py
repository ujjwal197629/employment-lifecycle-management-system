from django.contrib import admin

from .models import (
    ApplicationStage,
    Benefit,
    Company,
    Designation,
    Industry,
    Job,
    JobApplication,
    JobStage,
    Notification,
    Qualification,
    Skill,
)

from django.contrib.auth.models import Group

admin.site.unregister(Group)


@admin.register(Company)
class CompanyAdmin(admin.ModelAdmin):
    list_display = ["id", "name", "country", "approval_status", "is_verified", "permission_number"]
    list_display_links = ["name"]
    search_fields = ["name", "permission_number"]
    list_filter = ["country", "approval_status", "is_verified"]

    def recruiter_name(self, obj):
        return obj.recruiter.full_name


# @admin.register(Designation)
class DesignationAdmin(admin.ModelAdmin):
    pass


# @admin.register(Industry)
class IndustryAdmin(admin.ModelAdmin):
    pass


# @admin.register(Skill)
class SkillAdmin(admin.ModelAdmin):
    pass


# @admin.register(Benefit)
class BenefitAdmin(admin.ModelAdmin):
    pass

class JobStageInline(admin.StackedInline):
    model = JobStage
    extra = 0


@admin.register(Job)
class JobAdmin(admin.ModelAdmin):
    inlines = [JobStageInline]
    list_display = ["id", "title", "approval_status", "company_name"]
    search_fields = ["title"]
    list_filter = ["created_by__company", "approval_status"]
    readonly_fields = ["created_by", "stage_data"]
    list_display_links = ["title"]


# @admin.register(Qualification)
class QualificationAdmin(admin.ModelAdmin):
    pass


class ApplicationStageInline(admin.StackedInline):
    model = ApplicationStage
    extra = 0


@admin.register(JobApplication)
class JobApplicationAdmin(admin.ModelAdmin):
    list_display = ["id", "applicant", "applicant_name", "job", "status", "current_stage"]
    inlines = [ApplicationStageInline]
    search_fields = ["job__title", "applicant__full_name"]
    list_filter = ["job", "job__created_by__company"]
    list_display_links = ["applicant"]

    def applicant_name(self, obj):
        return obj.applicant.full_name
    
    def current_stage(self, obj):
        return obj.application_stage.current_stage or "N/A"


# @admin.register(Notification)
class NotificationAdmin(admin.ModelAdmin):
    pass


# @admin.register(ApplicationStage)
class ApplicationStageAdmin(admin.ModelAdmin):
    list_display = ["id", "application", "applicant", "job"]

    def applicant(self, obj):
        return obj.application.applicant.username

    def job(self, obj):
        return obj.application.job.title
