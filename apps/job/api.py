from django_filters.rest_framework import DjangoFilterBackend
from rest_framework import mixins, status
from rest_framework.decorators import action
from rest_framework.filters import SearchFilter
from rest_framework.permissions import AllowAny, IsAuthenticated
from rest_framework.exceptions import PermissionDenied
from rest_framework.response import Response
from rest_framework.views import APIView
from rest_framework.viewsets import (
    GenericViewSet,
    ModelViewSet,
    ReadOnlyModelViewSet,
    ViewSet,
)
from rest_framework.exceptions import ValidationError
from adapters.email.django_mail import DjangoMail
from apps.adminapi.custom_permissions import IsRecruiter
from apps.analytics.models import JobView
from apps.job.filters import CompanyFilterSet, JobFilterSet
from apps.users.api import get_response, get_tokens
from apps.users.models import Visitor
from apps.users.serializers import UserSerializer
from apps.users.utils import create_user_from_visitor
from core.libs.permission import IsAdmin, IsAdminOrRecruiter
from core.libs.serializers import CustomModelSerializer
from core.libs.utils import log_activity
from core.libs.viewsets import CustomModelViewSet

from .models import Company, Job, JobApplication, Notification
from .constants import COUNTRY_FLAG_DATA
from .serializers import (
    ApplyJobSerializer,
    CompanyDetailSerializer,
    CompanySerializer,
    HomeCompanySerializer,
    JobDetailSerializer,
    JobListSerializer,
    MyJobSerializer,
    NotificationSerializer,
    RecruiterJobApplySerializer,
)


class JobViewSet(ReadOnlyModelViewSet):

    # queryset = Job.approved_jobs().order_by("-created_at")
    # queryset = Job.objects.all().order_by("-created_at")
    serializer_class = JobListSerializer
    filter_backends = [DjangoFilterBackend, SearchFilter]
    search_fields = ["title", "company_name", "lot_number", "created_by__company__name"]
    filterset_class = JobFilterSet

    def get_queryset(self):
        user = self.request.user
        if (
            user.is_authenticated
            and user.user_type == "Recruiter"
        ):
            return Job.objects.filter(company=user.company).order_by(
                "-created_at"
            )
        elif user.is_authenticated and user.listing_manpower is not None:
            return Job.approved_jobs().filter(company=user.listing_manpower).order_by("-created_at")
        return Job.approved_jobs().filter(visibility="Post").order_by("-created_at")

    def list(self, request, *args, **kwargs):
        return super().list(request, *args, **kwargs)

    def get_serializer_class(self):
        if self.action == "retrieve":
            return JobDetailSerializer
        return super().get_serializer_class()

    def retrieve(self, request, *args, **kwargs):
        res = super().retrieve(request, *args, **kwargs)
        job = self.get_object()
        related_jobs = job.recommended_jobs
        related_jobs_data = JobListSerializer(
            related_jobs, many=True, context={"request": request}
        ).data
        res_data = res.data
        res_data["recommendations"] = related_jobs_data
        JobView.create(request.user, job)
        return Response(res_data)

    @action(detail=False)
    def defaults(self, request, *args, **kwargs):
        return Response(
            {
                "experiences": Job.experience_list(),
                "job_types": Job.job_types(),
                "countries": [x["country_name"] for x in COUNTRY_FLAG_DATA],
            }
        )

    @action(detail=False, methods=["GET"], url_path="by-company")
    def job_by_company(self, request):
        company_id = request.query_params("company")
        jobs = Job.objects.filter(company_id=company_id)
        data = JobListSerializer(jobs, many=True, context={"request": request}).data
        return Response(data)

    @action(detail=False, url_path="trending")
    def trending(self, request, *args, **kwargs):
        qs = self.filter_queryset(Job.trending_jobs())
        page = self.paginate_queryset(qs)
        if page is not None:
            serializer = self.get_serializer(page, many=True)
            return self.get_paginated_response(serializer.data)

        serializer = self.get_serializer(qs, many=True)
        return Response(serializer.data)

    @action(detail=False, methods=["GET"])
    def err(self, request):
        # mail = DjangoMail()
        # try:
        #     mail.send({"subject": "Test mail", "message": "Test message", "to":["bibek@kalodhunga.com"]})
        # except Exception as e:
        #     return Response(vars(e), status=400)

        res = 1 / 0
        return Response("")


class JobApplyViewSet(ViewSet):
    def create(self, request):
        user = request.user

        if not user.can_apply:
            # NOTE: DO NOT CHANGE THIS DETAIL STRING. IT WILL CRASH MOBILE APP.
            return Response(
                {
                    "detail": "You cannot apply to jobs because you have already passed interview."
                },
                status=400,
            )
        serializer = ApplyJobSerializer(data=request.data, context={"request": request})
        if serializer.is_valid(raise_exception=True):
            serializer.save()
            return Response("Job applied successfully", status=status.HTTP_200_OK)

        return Response(serializer.errors, status=status.HTTP_400_BAD_REQUEST) 
    
    @action(detail=False, methods=['POST'], permission_classes=[IsAdminOrRecruiter], url_path="apply-by-recruiter")
    def apply_by_recruiter(self, request, *args,  **kwargs):
        visitor_id = request.data.pop("visitor_id")
        visitor = Visitor.objects.get(id=visitor_id)
        full_name = visitor.full_name
        try:
            user = create_user_from_visitor(visitor)
        except ValidationError as e:
            return Response({"error": e.detail}, status=status.HTTP_400_BAD_REQUEST)
        serializer = RecruiterJobApplySerializer(data=request.data, context={"user": user, "request": request})
        if serializer.is_valid(raise_exception=True):
            job_application = serializer.save()
            log_activity(
                user=request.user,
                action="Applied visitor for Job",
                model_name="JobApplication",
                object_id=job_application.id,
                description = f"{request.user.username} applied visitor {full_name} for job {job_application.job.title}",
            )
            return Response("Job applied successfully", status=status.HTTP_200_OK)

        return Response(serializer.errors, status=status.HTTP_400_BAD_REQUEST) 

class MyJobsViewSet(ReadOnlyModelViewSet):
    from .filters import UserJobApplicationFilterSer

    queryset = JobApplication.objects.all()
    serializer_class = MyJobSerializer
    filter_backends = [DjangoFilterBackend]
    # filterset_fields = ["status"]
    filterset_class = UserJobApplicationFilterSer
    permission_classes = [IsAuthenticated]

    def get_queryset(self):
        queryset = super().get_queryset()
        return queryset.filter(applicant=self.request.user).order_by("-date_applied")


class CompanyViewSet(ModelViewSet):
    serializer_class = CompanySerializer
    permission_classes = [IsAuthenticated, IsAdminOrRecruiter]

    def get_queryset(self):
        company = self.request.user.company
        return Company.objects.filter(id=company.id)

    def perform_create(self, serializer):
        company = serializer.save()
        self.request.user.company = company
        self.request.user.save()

    def create(self, request, *args, **kwargs):
        if request.user.company is not None:
            raise PermissionDenied("You have already filled company details")
        super().create(request, *args, **kwargs)
        user = request.user
        tokens = get_tokens(user)
        login_res = get_response(user.get_login_response(), tokens)
        return Response(login_res, status=201)


class UserCompanyViewSet(ReadOnlyModelViewSet):
    queryset = Company.objects.filter(approval_status="Approved").order_by(
        "-created_at"
    )
    serializer_class = CompanySerializer
    permission_classes = [AllowAny]
    filter_backends = [DjangoFilterBackend, SearchFilter]
    search_fields = ["name"]
    filterset_class = CompanyFilterSet

    def get_serializer_class(self):
        if self.action == "retrieve":
            return CompanyDetailSerializer
        return super().get_serializer_class()
    
    def retrieve(self, request, *args, **kwargs):
        instance = self.get_object()
        serializer = self.get_serializer(instance, context={'request': request})
        return Response(serializer.data)


class NotificationViewSet(ReadOnlyModelViewSet):
    # queryset = Notification.objects.order_by("-created_at")
    serializer_class = NotificationSerializer

    def get_queryset(self):
        from django.db.models import Count

        user_not_specified = Notification.objects.annotate(
            users_count=Count("users")
        ).filter(users_count=0)
        specific_user = self.request.user.notifications.all().annotate(
            users_count=Count("users")
        )
        combined = specific_user.union(user_not_specified)
        return combined.order_by("-created_at")

    @action(detail=True, methods=["PATCH"], url_path="mark-as-read")
    def mark_as_read(self, request, pk):
        notification = Notification.objects.get(id=pk)
        notification.read_by.add(request.user)
        return Response({"status": "success"})


class HomePageView(APIView):
    permission_classes = [AllowAny]

    def get(self, request):
        jobs = Job.trending_jobs()[:6]
        companies = Company.objects.all().order_by("-created_at")[:6]
        data = {
            "jobs": JobListSerializer(jobs, many=True).data,
            "companies": HomeCompanySerializer(
                companies, many=True, context={"request": request}
            ).data,
        }
        return Response(data)
