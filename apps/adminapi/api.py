from django_filters.rest_framework import DjangoFilterBackend
from rest_framework import mixins, status, viewsets
from rest_framework.decorators import action, api_view
from rest_framework.exceptions import APIException, ValidationError
from rest_framework.parsers import FormParser, JSONParser, MultiPartParser
from rest_framework.permissions import IsAuthenticated
from rest_framework.response import Response

from apps.adminapi.filters import JobApplicationFilterSet
from apps.applications.models import Medical, Orientation, PoliceReport, Shram, Ticket
from apps.applications.serializers import InterviewStageListSerializer
from apps.job.api import JobViewSet
from apps.job.constants import APPLICATION_STAGES, COUNTRY_FLAG_DATA
from apps.job.filters import JobFilterSet
from apps.job.models import Job, JobApplication, Notification
from apps.job.serializers import JobListSerializer
from apps.users.models import Education
from core.libs.permission import IsAdminOrRecruiter
from core.libs.utils import advance_application_stage, log_activity

# from silk.profiling.profiler import silk_profile

from .custom_permissions import IsRecruiter
from .models import Interview
from apps.applications.models import (
    Medical,
    Shram,
    Ticket,
    Orientation,
    PoliceReport,
)
from .serializers import (  # ChangeStatusSerializer,
    InterviewListSerialzier,
    InterviewSerializer,
    JobApplicationSerializer,
    JobCreateSerializer,
    JobInterviewInfoSerializer,
    JobMedicalInfoSerializer,
    JobOrientationInfoSerializer,
    JobPolicReportInfoSerializer,
    JobShramInfoSerializer,
    JobTicketInfoSerializer,
    JobUpdateSerializer,
    ScheduleInterviewSerializer,
)


class AdminJobViewSet(
    mixins.ListModelMixin,
    mixins.CreateModelMixin,
    mixins.UpdateModelMixin,
    mixins.DestroyModelMixin,
    mixins.RetrieveModelMixin,
    viewsets.GenericViewSet,
):
    permission_classes = [IsAuthenticated, IsAdminOrRecruiter]
    parser_classes = [MultiPartParser, JSONParser]
    filter_backends = [DjangoFilterBackend]
    filterset_class = JobFilterSet

    def get_queryset(self):
        return Job.objects.filter(company=self.request.user.company).order_by(
            "-created_at"
        )

    def get_serializer_class(self):
        if self.action in ["create", "retrieve"]:
            return JobCreateSerializer
        elif self.action in ["update", "partial_update"]:
            return JobUpdateSerializer
        return JobListSerializer
    
    def create(self, request, *args, **kwargs):
        serializer = self.get_serializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        self.perform_create(serializer)
        job = serializer.instance
        log_activity(
        user=request.user,
        action="Created Job",
        model_name="Job",
        object_id=job.id,
        description = f"{request.user.username} created new Job {job.title}"
        )
        return Response(serializer.data, status=201)

    def update(self, request, *args, **kwargs):
        super().update(request, *args, **kwargs)
        job = self.get_object()
        log_activity(
            user=request.user,
            action="Updated Job",
            model_name="Job",
            object_id=job.id,
            description = f"{request.user.username} updated new Job {job.title}"
        )
        return Response(
            {"message": "Job updated successfully"}, status=status.HTTP_200_OK
        )

    def destroy(self, request, *args, **kwargs):
        instance = self.get_object()
        instance.is_deleted = True
        instance.save()
        log_activity(
            user=request.user,
            action="Deleted Job",
            model_name="Job",
            object_id=instance.id,
            description = f"{request.user.username} deleted Job {instance.title}"
        )
        return Response(
            {"message": "Job deleted successfully"}, status=status.HTTP_204_NO_CONTENT
        )

    @action(detail=False)
    def defaults(self, request, *args, **kwargs):
        res = {}
        res["countries"] = [x["country_name"] for x in COUNTRY_FLAG_DATA]
        return Response(res)

    @action(detail=True, url_path="stage-data")
    def stage_data(self, request, pk, *args, **kwargs):
        job = self.get_object()
        stages = job.stages.order_by("order").all()
        stage_data = [
            {"name": stage.name, "order": stage.order, "stage_data": stage.stage_data}
            for stage in stages
        ]
        return Response(stage_data)
    
    @action(detail=True, methods=["POST", "GET"], url_path="interview-data")
    def interview_data(self, request, pk, *args, **kwargs):
        job = self.get_object()
        job_stage = job.stages.get(name="Interview")
        if request.method == "GET":
            return  Response(job_stage.stage_data)
        elif request.method == "POST":
            serializer = JobInterviewInfoSerializer(data=request.data)
            if serializer.is_valid():
                job_stage.stage_data = serializer.data
                job_stage.save()
                interview_data = {
                    "message":serializer.validated_data.get("message"),
                    "interview_date":serializer.validated_data.get("interview_date"),
                    "interview_time":serializer.validated_data.get("interview_time"),
                    "interview_type":serializer.validated_data.get("interview_type"),
                    "location":serializer.validated_data.get("location"),
                    "email":serializer.validated_data.get("email"),
                    "link":serializer.validated_data.get("link"),
                    "scheduled_by":self.request.user,
                    "company":job.company,
                     "order":job_stage.order,
                    }
                applications = JobApplication.objects.filter(job=job)
                if not applications.exists():
                    pass
                else:
                    for application in applications:
                        Interview.objects.update_or_create(
                            application=application, defaults=interview_data
                        )
                log_activity(
                    user=request.user,
                    action="Updated interview data",
                    model_name="Job",
                    object_id=job.id,
                    description = f"{request.user.username} updated interview data for job {job.title}"
                )
                return Response(serializer.data)
            raise APIException({"detail": "The data you provided is not valid."})
                

    @action(detail=True, methods=["POST", "GET"], url_path="medical-data")
    def medical_data(self, request, pk, *args, **kwargs):
        job = self.get_object()
        job_stage = job.stages.get(name="Medical")
        if request.method == "GET":
            return Response(job_stage.stage_data)
        elif request.method == "POST":
            serializer = JobMedicalInfoSerializer(data=request.data)
            if serializer.is_valid():
                job_stage.stage_data = serializer.data
                print(serializer.data)
                job_stage.save()
                medical_data = {
                    "medical_date": serializer.validated_data.get("medical_date"),
                    "website_link": serializer.validated_data.get("website_link"),
                    "cost": serializer.validated_data.get("cost"),
                    "queries_contact_number": serializer.validated_data.get("queries_contact_number"),
                    "medical_provided_by_manpower": serializer.validated_data.get(
                        "medical_provided_by_manpower", False
                    ),
                    "service": serializer.validated_data.get("service"),
                    "service_contact_number": serializer.validated_data.get(
                        "service_contact_number"
                    ),
                    "company": job.company,
                    "order":job_stage.order
                }
                applications = JobApplication.objects.filter(job=job)
                if not applications.exists():
                    pass
                else:
                    for application in applications:
                        Medical.objects.update_or_create(
                            application=application, defaults=medical_data
                        )
                log_activity(
                    user=request.user,
                    action="Updated medical data",
                    model_name="Job",
                    object_id=job.id,
                    description = f"{request.user.username} updated medical data for job {job.title}"
                )
                return Response(serializer.data)
            raise APIException({"detail": "The data you provided is not valid."})

    @action(detail=True, methods=["POST", "GET"], url_path="police-report-data")
    def police_report_data(self, request, pk, *args, **kwargs):
        job = self.get_object()
        job_stage = job.stages.get(name="PoliceReport")
        if request.method == "GET":
            return Response(job_stage.stage_data)
        elif request.method == "POST":
            serializer = JobPolicReportInfoSerializer(data=request.data)
            if serializer.is_valid():
                job_stage.stage_data = serializer.data
                job_stage.save()
                police_report_data = {
                    "official_link": serializer.validated_data.get("official_link"),
                    "company":  job.company,
                    "order":job_stage.order
                }
                applications = JobApplication.objects.filter(job=job)
                if not applications.exists():
                    pass
                else:
                    for application in applications:
                        PoliceReport.objects.update_or_create(
                            application=application,
                            defaults=police_report_data
                        )
                log_activity(
                    user=request.user,
                    action="Updated police report data",
                    model_name="Job",
                    object_id=job.id,
                    description = f"{request.user.username} updated police report data for job {job.title}"
                )
                return Response(serializer.data)
            raise APIException({"detail": "The data you provided is not valid."})

    @action(detail=True, methods=["POST", "GET"], url_path="orientation-data")
    def orientation_data(self, request, pk, *args, **kwargs):
        job = self.get_object()
        job_stage = job.stages.get(name="Orientation")
        if request.method == "GET":
            return Response(job_stage.stage_data)
        elif request.method == "POST":
            serializer = JobOrientationInfoSerializer(data=request.data)
            if serializer.is_valid():
                job_stage.stage_data = serializer.data
                job_stage.save()
                orientation_data = {
                    "venue": serializer.validated_data.get("venue"),
                    "date": serializer.validated_data.get("date"),
                    "time": serializer.validated_data.get("time"),
                    "company":  job.company,
                    "order":job_stage.order
                }
                applications = JobApplication.objects.filter(job=job)
                if not applications.exists():
                    pass
                else:
                    for application in applications:
                        Orientation.objects.update_or_create(
                            application=application, defaults=orientation_data
                        )
                log_activity(
                    user=request.user,
                    action="Updated orientation data",
                    model_name="Job",
                    object_id=job.id,
                    description = f"{request.user.username} updated orientation data for job {job.title}"
                )
                return Response(serializer.data)
            raise APIException({"detail": "The data you provided is not valid."})

    @action(detail=True, methods=["POST", "GET"], url_path="ticket-data")
    def ticket_data(self, request, pk, *args, **kwargs):
        job = self.get_object()
        job_stage = job.stages.get(name="Ticket")
        if request.method == "GET":
            return Response(job_stage.stage_data)
        elif request.method == "POST":
            serializer = JobTicketInfoSerializer(data=request.data)
            if serializer.is_valid():
                job_stage.stage_data = serializer.data
                job_stage.save()
                ticket_data = {
                    "receiving_time": serializer.validated_data.get("receiving_time"),
                    "receiving_date": serializer.validated_data.get("receiving_date"),
                    "receiving_address": serializer.validated_data.get(
                        "receiving_address"
                    ),
                    "company": job.company,
                    "order": job_stage.order,
                }
                applications = JobApplication.objects.filter(job=job)
                if not applications.exists():
                    pass
                else:
                    for application in applications:
                        Ticket.objects.update_or_create(
                            application=application, defaults=ticket_data
                        )
                log_activity(
                    user=request.user,
                    action="Updated ticket data",
                    model_name="Job",
                    object_id=job.id,
                    description = f"{request.user.username} updated ticket data for job {job.title}"
                )
                return Response(serializer.data)
            raise APIException({"detail": "The data you provided is not valid."})

    @action(detail=True, methods=["POST", "GET"], url_path="shram-data")
    def shram_data(self, request, pk, *args, **kwargs):
        job = self.get_object()
        job_stage = job.stages.get(name="Shram")
        if request.method == "GET":
            return Response(job_stage.stage_data)
        elif request.method == "POST":
            serializer = JobShramInfoSerializer(data=request.data)
            if serializer.is_valid():
                job_stage.stage_data = serializer.data
                job_stage.save()
                shram_data = {
                    "job_position": serializer.validated_data.get("job_position"),
                    "job_salary": serializer.validated_data.get("job_salary"),
                    "company_name": serializer.validated_data.get("company_name"),
                    "working_hours": serializer.validated_data.get("working_hours"),
                    "investment_required": serializer.validated_data.get(
                        "investment_required"
                    ),
                    "company": job.company,
                    "order": job_stage.order,
                }
                applications = JobApplication.objects.filter(job=job)
                if not applications.exists():
                    pass
                else:
                    for application in applications:
                        Shram.objects.update_or_create(
                            application=application, defaults=shram_data
                        )
                log_activity(
                    user=request.user,
                    action="Updated shram data",
                    model_name="Job",
                    object_id=job.id,
                    description = f"{request.user.username} updated shram data for job {job.title}"
                )
                return Response(serializer.data)
            raise APIException({"detail": "The data you provided is not valid."})


class JobApplicationViewSet(mixins.ListModelMixin, viewsets.GenericViewSet):
    queryset = JobApplication.objects.all()
    serializer_class = JobApplicationSerializer
    filter_backends = [DjangoFilterBackend]
    filterset_fields = ["status"]
    permission_classes = [IsAuthenticated, IsAdminOrRecruiter]

    def get_queryset(self):
        queryset = super().get_queryset()
        # job_id = self.kwargs.get("job_id")
        job_id = self.kwargs.get("job_id")
        if job_id:
            queryset = queryset.filter(job_id=job_id)
        return queryset.select_related('medical', 'interview', 'shram', 'police_report', 'orientation', 'ticket')
    
    
    def list(self, request, *args, **kwargs):
        queryset = self.filter_queryset(self.get_queryset())
        serializer = self.get_serializer(queryset, many=True)
        res = []
        for item in serializer.data:
            obj = {
                "application_id": item["id"],
                "application_stage": item["status"],
                "applicant": item["applicant"],
                "medical": item["medical"],
                "interview": item["interview"],
                "shram": item["shram"],
                "police_report": item["police_report"],
                "orientation": item["orientation"],
                "ticket": item["ticket"],
            }
            res.append(obj)
        return Response(res)

    @action(methods=["POST"], detail=False, url_path="change-status")
    def change_status(self, request, *args, **kwargs):
        status = request.data.get("status")
        application_id = request.data.get("application_id")
        application = JobApplication.objects.get(id=application_id)
        application.status = status

        application.save()
        if application.status == "Rejected":
            try:
                application.interview.delete()
            except:
                pass
            Notification.create(
                "reject_application",
                {
                    "job_title": application.job.title,
                    "manpower": application.job.created_by.company.name,
                    "applicant_id": application.applicant.id,
                    "job_id": application.job_id,
                },
            )

        if application.status == "Approved":
            Notification.create(
                "accept_application",
                {
                    "job_title": application.job.title,
                    "manpower": application.job.created_by.company.name,
                    "applicant_id": application.applicant.id,
                    "job_id": application.job_id,
                },
            )
        return Response({"message": "Success"}, status=200)

    @action(methods=["GET"], detail=False)
    def candidates(self, request, *args, **kwargs):
        qs = JobApplication.objects.filter(job__created_by=request.user)
        serializer = self.get_serializer(qs, many=True)
        return Response({serializer.data})


class CandidateViewSet(viewsets.ReadOnlyModelViewSet):
    queryset = JobApplication.objects.all()
    serializer_class = JobApplicationSerializer
    filter_backends = [DjangoFilterBackend]
    filterset_class = JobApplicationFilterSet
    permission_classes = [IsAuthenticated, IsRecruiter]

    # @silk_profile(name="Candidates List")
    def list(self, request, *args, **kwargs):
        return super().list(request, *args, **kwargs)

    def get_queryset(self):
        return (
            JobApplication.objects.select_related("job", "applicant__verification_id")
            .prefetch_related(
                "applicant__educations",
                "applicant__experiences",
                "applicant__skills",
                "applicant__certificates",
            )
            .filter(job__company=self.request.user.company)
        )

    @action(methods=["GET"], detail=False)
    def defaults(self, request, *args, **kwargs):
        res = {}
        # res["countries"] = [
        #     {"country_name": x["country_name"], "flag_url": x["flag_url"]}
        #     for x in COUNTRY_FLAG_DATA
        # ]
        res["countries"] = [x[0] for x in Job.available_countries()]
        res["educations"] = Education.objects.values("id", "course_name")
        res["stages"] = APPLICATION_STAGES
        return Response(res)


class InterviewViewSet(
    mixins.CreateModelMixin,
    mixins.ListModelMixin,
    mixins.UpdateModelMixin,
    mixins.RetrieveModelMixin,
    viewsets.GenericViewSet,
):
    # queryset = Interview.objects.all()
    serializer_class = ScheduleInterviewSerializer
    filter_backends = [DjangoFilterBackend]
    filterset_fields = ["application__job"]
    permission_classes = [IsAuthenticated, IsAdminOrRecruiter]

    def get_queryset(self):
        qs = (
            Interview.objects.select_related()
            .prefetch_related()
            .filter(company=self.request.user.company)
            .order_by("-created_at")
        )
        return qs

    def get_serializer_class(self):
        if self.action == "list":
            return InterviewListSerialzier
        if self.action in ["update", "partial-update"]:
            return InterviewStageListSerializer

        return super().get_serializer_class()

    def perform_create(self, serializer):
        serializer.save(scheduled_by=self.request.user)

    @action(detail=True, methods=["PATCH"], url_path="change-datetime")
    def change_datetime(self, request, *args, **kwargs):
        interview_id = request.data.get("id")
        interview_type = request.data.get("interview_type")
        interview_date = request.data.get("interview_date")
        interview_time = request.data.get("interview_time")
        interview = self.get_object()
        if interview_date:
            interview.interview_date = interview_date
        if interview_time:
            interview.interview_time = interview_time
        interview.save()

        # Create notification object
        # application=interview.application
        job = interview.application.job
        Notification.create(
            "change_schedule",
            {
                "job_title": job.title,
                "application_id": interview.application.id,
                "interview_type": interview.interview_type,
                "new_interview_date": interview.interview_date,
                "new_interview_time": interview.interview_time,
            },
        )
        # TODO: fix notification
        # notification = Notification.objects.create(
        #     job=job,
        #     heading="Interview Date Change",
        #     body=f"<p>The scheduled date of your interview for the job <strong style='color:red;'>{job.title}</strong> has been postponed to <strong style='color:red;'>{interview.interview_date}</strong>. All the best for your interview!!</p>",
        #     notification_event="Interview_Date_Modification",
        # )
        # notification.users.set([interview.application.applicant])
        return Response("Date Changed Successfully")

    def update(self, request, *args, **kwargs):
        interview = self.get_object()
        serializer = self.get_serializer(interview, data=request.data, partial=True)
        serializer.is_valid(raise_exception=True)
        log_activity(
            user=request.user,
            action="Updated interview",
            model_name="Interview",
            object_id=interview.id,
            description=f"{request.user.username} updated interview data for applicant {interview.application.applicant.full_name}"
        )

        self.perform_update(serializer)
        return Response(serializer.data)
    
    @action(detail=True, methods=["PATCH"])
    def approve(self, request, *args, **kwargs):
        interview = self.get_object()
        interview.status = "Passed"
        interview.save()
        advance_application_stage(interview)
        log_activity(
            user = request.user,
            action = "Approved",
            model_name = "Interview",
            object_id = interview.id,
            description = f"{request.user.username} approved interview for applicant {interview.application.applicant.full_name}"
        )
        return Response({"message": "Interview Approved"}, status=200)

    @action(detail=True, methods=["PATCH"])
    def reject(self, request, *args, **kwargs):
        interview = self.get_object()
        interview.status = "Failed"
        interview.save()
        interview.application.status = "Closed"
        interview.application.save()
        log_activity(
            user = request.user,
            action = "Rejected",
            model_name = "Interview",
            object_id = interview.id,
            description = f"{request.user.username} rejected interview for applicant {interview.application.applicant.full_name}"
        )
        return Response({"message": "Interview Rejected"}, status=200)

    @action(detail=False, methods=["GET"], url_path="get-by-application-id")
    def get_by_application_id(self, request, *args, **kwargs):
        application_id = request.query_params.get("id")
        try:
            interview = Interview.objects.get(application_id=application_id)
            serializer = self.get_serializer(interview)
            return Response(serializer.data)
        except Interview.DoesNotExist:
            return Response(
                {"detail": "Interview for this application doesnot exists"}, status=404
            )


@api_view(["GET"])
def recruiter_home(request):

    res = {}

    # TODO: Analytics Data
    analytics_data = {}
    analytics_data = {
        "interview": Interview.objects.filter(application__job__company=request.user.company, application__status="Interview").count(),
        "medical": Medical.objects.filter(application__job__company=request.user.company, application__status="Medical").count(),
        "police_report": PoliceReport.objects.filter(application__job__company=request.user.company, application__status="PoliceReport").count(),
        "shram": Shram.objects.filter(application__job__company=request.user.company, application__status="Shram").count(),
        "orientation": Orientation.objects.filter(application__job__company=request.user.company, application__status="Orientation").count(),
        "ticket": Ticket.objects.filter(application__job__company=request.user.company, application__status="Ticket").count(),
    }
    res["analytics"] = analytics_data
    # TODO: Recent Jobs
    recent_jobs_qs = Job.objects.filter(company=request.user.company).order_by(
        "-created_at"
    )[:6]
    res["recent_jobs"] = JobListSerializer(
        recent_jobs_qs, many=True, context={"request": request}
    ).data
    # TODO: Limited time jobs
    limited_jobs_qs = Job.objects.filter(company=request.user.company).order_by(
        "-created_at"
    )[:6]
    res["limited_jobs"] = JobListSerializer(
        limited_jobs_qs, many=True, context={"request": request}
    ).data
    res["approval_status"] = request.user.approval_status
    # interview_stage_count = Interview.objects.filter(scheduled_by=request.user).count()
    # res["interview_stage"] = interview_stage_count
    return Response(res)
