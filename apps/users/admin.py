from django.contrib import admin
from apps.job.models import Notification
from typing import Any

from .models import (
    OTP,
    ArchivedUser,
    Education,
    Experience,
    Invitation,
    RequestLog,
    Setting,
    User,
    UserData,
    VerificationId,
    Certificate,
    Other,
    Language,
    CV,
    Visitor,
    UserPermissions
)


class ReadOnlyModelAdmin(admin.ModelAdmin):
    def has_add_permission(self, request, obj=None):
        return False

    def changeform_view(self, request, object_id=None, form_url="", extra_context=None):
        extra_context = extra_context or {}
        extra_context["show_save_and_continue"] = False
        extra_context["show_save"] = False
        extra_context["show_delete"] = False
        return super().changeform_view(request, object_id, extra_context=extra_context)


@admin.register(OTP)
class OTPAdmin(admin.ModelAdmin):
    list_display = ["otp", "otp_type", "user", "created_at"]
    readonly_fields = ["created_at", "updated_at"]


class ExperienceInline(admin.StackedInline):
    model = Experience
    extra = 0


class EducationInline(admin.StackedInline):
    model = Education
    extra = 0


class VerificationIdInline(admin.StackedInline):
    model = VerificationId
    extra = 0


class CVInline(admin.StackedInline):
    model = CV
    extra = 0


class CertificateInline(admin.StackedInline):
    model = Certificate
    extra = 0


@admin.register(User)
class UserAdmin(admin.ModelAdmin):
    list_display = ["id", "username", "email"]
    inlines = [
        ExperienceInline,
        EducationInline,
        VerificationIdInline,
        CVInline,
        CertificateInline,
    ]

    def save_model(self, request: Any, obj: Any, form: Any, change: Any) -> None:

        password = request.POST.get("password")
        try:
            if not form.initial["password"] == password:
                obj.set_password(password)
        except:
            obj.set_password(password)
        return super().save_model(request, obj, form, change)


@admin.register(Visitor)
class VisitorAdmin(admin.ModelAdmin):
    list_display = ["id", "full_name", "email"]
    inlines = [
        ExperienceInline,
        EducationInline,
        VerificationIdInline,
    ]


# @admin.register(UserData)
class UserDataAdmin(admin.ModelAdmin):
    list_display = ["id", "full_name", "phone_number"]


@admin.register(RequestLog)
class RequestLogAdmin(ReadOnlyModelAdmin):  #
    list_display = ["id", "user", "endpoint", "method", "response_code", "created_at"]
    ordering = ["-id"]
    readonly_fields = [
        "id",
        "endpoint",
        "user",
        "response_code",
        "method",
        "remote_address",
        "exec_time",
        "body_response",
        "body_request",
        "created_at",
    ]
    list_filter = ["response_code", "method"]
    search_fields = ["endpoint", "user"]


@admin.register(Setting)
class SettingAdmin(admin.ModelAdmin):
    pass


@admin.register(ArchivedUser)
class ArchivedUserAdmin(admin.ModelAdmin):
    pass

@admin.register(Invitation)
class UserAdmin(admin.ModelAdmin):
    list_display = ["id", "full_name", "token", "email"]
    
admin.site.register(UserPermissions)
