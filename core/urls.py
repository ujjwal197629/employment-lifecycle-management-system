from django.conf import settings
from django.conf.urls.static import static
from django.contrib import admin
from django.urls import include, path
from fcm_django.api.rest_framework import FCMDeviceAuthorizedViewSet
from rest_framework.routers import DefaultRouter, SimpleRouter
from rest_framework_simplejwt.views import TokenRefreshView

from apps.adminapi import api as admin_api
from apps.job import api as job_api
from apps.users import api as user_api
from apps.config import api as config_api
from apps.applications import api as application_api
from apps.superadmin import api as superadmin_api

router = DefaultRouter() if settings.DEBUG else SimpleRouter()

# Auth Apis
router.register("auth", user_api.UserCreateViewSet, basename="auth")

# User Apis
router.register("send-invitation", user_api.InvitationViewSet,  basename="send-invitation")
router.register("user", user_api.UserViewSet, basename="user")
router.register("experience", user_api.ExperienceViewSet, basename="experience")
router.register("educations", user_api.EducationViewSet, basename="education")
router.register(
    "verification-id", user_api.VerificationIdViewSet, basename="verification_id"
)
router.register("cv", user_api.CVViewSet, basename="cv")
router.register("certificates", user_api.CertificateViewSet, basename="certificates")
router.register("userdata", user_api.UserDataViewSet, basename="userdata")
router.register("fcm-token", user_api.FcmTokenViewSet, basename="fcm-token")

#Visitor Apis
router.register("visitors", user_api.VisitorViewSet, basename="visitors")

# Job Apis
router.register("job", job_api.JobViewSet, basename="job")
router.register("apply-job", job_api.JobApplyViewSet, basename="apply-job")
router.register("my-jobs", job_api.MyJobsViewSet, basename="my-jobs")
router.register("companies", job_api.UserCompanyViewSet, basename="companies")
router.register("notification", job_api.NotificationViewSet, basename=" notification")
router.register("company-details", job_api.CompanyViewSet, basename="company-details")

# Admin Apis
router.register("posted-jobs", admin_api.AdminJobViewSet, basename="posted-jobs")
router.register(
    "job/(?P<job_id>\d+)/applicants",
    admin_api.JobApplicationViewSet,
    basename="applicants",
)
router.register("candidates", admin_api.CandidateViewSet, basename="candidates")
router.register("interview", admin_api.InterviewViewSet, basename="interview")

#Application Apis
router.register("medical", application_api.MedicalViewSet, basename="medical")
router.register("shram",  application_api.ShramViewSet, basename="shram")
router.register("police-report", application_api.PoliceReportViewSet, basename="police-report")
router.register("orientation", application_api.OrientationViewSet, basename="orientation")
router.register("ticket", application_api.TicketViewSet, basename="ticket")

#superadmin
router.register("activity-logs", superadmin_api.ActivityLogViewSet, basename="activity-logs")
# Other Apis
router.register("devices", FCMDeviceAuthorizedViewSet, basename="devices")

# Config Apis
router.register("page", config_api.PageViewSet, basename="page")

urlpatterns = [
    path("admin/", admin.site.urls),
    path("api/v1/", include(router.urls)),
    path("api/v1/token/refresh/", TokenRefreshView.as_view(), name="token_refresh"),
    path(
        "api/v1/redirect/", user_api.GoogleLoginRedirectApi.as_view(), name="redirect"
    ),
    path("api/v1/callback/", user_api.GoogleLoginApi.as_view(), name="callback"),
    path("api/v1/recruiter-home/", admin_api.recruiter_home),
    path("ckeditor5/", include("django_ckeditor_5.urls")),
    path(
        "api/v1/auth/token-login/",
        user_api.GoogleTokenLogin.as_view(),
        name="token-login",
    ),
    path("api/v1/home/", job_api.HomePageView.as_view(), name="home"),
    path("api/v1/appconfig/", config_api.AppConfigView.as_view()),
    path("api/v1/accept-invitation/<str:token>/", user_api.AcceptInvitationView.as_view())
] + static(settings.MEDIA_URL, document_root=settings.MEDIA_ROOT)

# urlpatterns += patterns('', url(r'^silk', include('silk.urls', namespace='silk')))

# urlpatterns += [path("__silk__/", include("silk.urls"))]

if settings.DEBUG:
    urlpatterns += [
        path("__debug__/", include("debug_toolbar.urls")),
    ]
