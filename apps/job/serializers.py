from rest_framework import serializers

from apps.adminapi.models import Interview
from apps.applications.models import Medical, Orientation, PoliceReport, Shram, Ticket
from apps.users.serializers import UserListSerializer, UserSerializer
from core.libs.serializers import CustomModelSerializer

from .models import ApplicationStage, Company, Job, JobApplication, Notification, Skill, JobStage


class JobListSerializer(CustomModelSerializer):
    class Meta:
        model = Job

        fields = [
            "id",
            "title",
            "total_available_positions",
            "monthly_salary",
            "annual_salary",
            "time_to_process",
            "job_location",
            "location",
            "total_applicants",
            "published_date",
            "image",
            "status",
            "approval_status",
            "company_name",
            "visa_ticket_provision",
            "initial_investment",
            "working_hours",
            "visibility",
        ]

    def to_representation(self, instance):
        res = super().to_representation(instance)
        return res


class JobDetailSerializer(CustomModelSerializer):
    industry = serializers.ReadOnlyField(source="industry.name")
    designation = serializers.ReadOnlyField(source="designation.name")
    skills = serializers.SerializerMethodField()
    # benefits = serializers.SerializerMethodField()
    qualifications = serializers.SerializerMethodField()
    stages = serializers.SerializerMethodField()
    monthly_salary = serializers.ReadOnlyField()
    total_applicants = serializers.ReadOnlyField()
    location = serializers.ReadOnlyField()
    published_date = serializers.ReadOnlyField()
    is_applied = serializers.SerializerMethodField()
    time_to_process = serializers.ReadOnlyField()
    cv = serializers.SerializerMethodField()

    def get_cv(self, instance):
        user = self.context["request"].user
        if not user.id:
            return False
        return user.is_cv_complete

    def get_is_applied(self, instance):
        request = self.context.get("request")
        # TODO
        if request and hasattr(request, "user") and request.user.is_authenticated:
            user = request.user

            return JobApplication.objects.filter(job=instance, applicant=user).exists()
        return False

    # def get_benefits(self, instance):
    #     return [x.name for x in instance.benefits.all()]

    def get_skills(self, instance):
        return [x.name for x in instance.skills.all()]

    def get_qualifications(self, instance):
        # TODO
        ret = [x.name for x in instance.qualifications.all()]
        # print(ret)
        return ret
    
    def get_stages(self, instance):
        stages = instance.stages.order_by('order').all()
        return [
        {
            "name": stage.name,
            "order": stage.order,
            "stage_data": stage.stage_data
        }
        for stage in stages
        ]
    class Meta:
        model = Job
        exclude = [
            "created_at",
            "updated_at",
            # "company",
        ]

    def to_representation(self, instance):
        res = super().to_representation(instance)
        res["qualifications"] = (
            [] if res["qualifications"] == "" else res["qualifications"]
        )
        res["skills"] = [] if res["skills"] == "" else res["skills"]
        # res["benefits"] = [] if res["benefits"] == "" else res["benefits"]
        return res


class ApplyJobSerializer(CustomModelSerializer):
    class Meta:
        model = JobApplication
        fields = ["job"]

    def create(self, validated_data):
        validated_data["applicant_id"] = self.context["request"].user.id
        instance = super().create(validated_data)
        company = instance.job.company
        
        job_stages = instance.job.stages.all()
        for stage in job_stages:
            if stage.stage_data:
                if stage.name ==  "Interview":
                    Interview.objects.create(application=instance, company=company, order=stage.order, **stage.stage_data)
                elif stage.name=="Medical":
                    Medical.objects.create(application=instance, company=company, order =stage.order, **stage.stage_data)
                elif stage.name=="Shram":
                    Shram.objects.create(application=instance, company=company, order=stage.order, **stage.stage_data)
                elif stage.name=="PoliceReport":
                    PoliceReport.objects.create(application=instance, company=company, order=stage.order, **stage.stage_data)
                elif stage.name == "Orientation":
                    Orientation.objects.create(application=instance, company=company, order=stage.order, **stage.stage_data)
                elif stage.name == "Ticket":
                    Ticket.objects.create(application=instance, company=company, order=stage.order, **stage.stage_data)
        
        initial_stage = job_stages.filter(order=1).first()
        if initial_stage:
            instance.status = initial_stage.name
            instance.save()        

        Notification.create(
            "apply_job",
            {
                "job_title": instance.job.title,
                "recruiter_id": instance.job.created_by.id,
                "job_id": instance.job.id,
            },
        )
        return instance

class RecruiterJobApplySerializer(CustomModelSerializer):
    class Meta:
        model = JobApplication
        fields = ["job"]
    
    def create(self, validated_data):
        applicant = self.context['user']
        validated_data['applicant'] = applicant
        instance = super().create(validated_data)
        company = instance.job.company
        job_stages = instance.job.stages.all()
        for stage in job_stages:
            if stage.stage_data:
                if stage.name ==  "Interview":
                    Interview.objects.create(application=instance, company=company, order=stage.order, **stage.stage_data)
                elif stage.name=="Medical":
                    Medical.objects.create(application=instance, company=company, order=stage.order, **stage.stage_data)
                elif stage.name=="Shram":
                    Shram.objects.create(application=instance, company=company, order=stage.order, **stage.stage_data)
                elif stage.name=="PoliceReport":
                    PoliceReport.objects.create(application=instance, company=company, order=stage.order, **stage.stage_data)
                elif stage.name == "Orientation":
                    Orientation.objects.create(application=instance, company=company, order=stage.order, **stage.stage_data)
                elif stage.name == "Ticket":
                    Ticket.objects.create(application=instance, company=company, order=stage.order, **stage.stage_data)
                    
        initial_stage = job_stages.filter(order=1).first()
        if initial_stage:
            instance.status = initial_stage.name
            instance.save()        

        return instance
        

class JobMinSerialzier(CustomModelSerializer):
    class Meta:
        model = Job
        fields = ["id", "title", "company_name", "location"]


class InterviewMinSerializer(CustomModelSerializer):
    # application = JobApplicationSerializer(read_only=True)

    class Meta:
        model = Interview
        fields = [
            "id",
            # "application",
            "interview_date",
            "interview_time",
            "interview_type",
            "phone_number",
            "email",
            "location",
            "link",
        ]


class MyJobSerializer(CustomModelSerializer):
    job = JobMinSerialzier(read_only=True)
    interview = InterviewMinSerializer(read_only=True)

    # def get_interview(self, instance):
    #     # import ipdb; ipdb.set_trace()
    #     try:
    #         interview = instance.interview
    #         return InterviewMinSerializer(interview).data
    #     except AttributeError:
    #         return {}

    class Meta:
        model = JobApplication
        fields = ["job", "date_applied", "status", "interview"]

    def to_representation(self, instance):
        rep = super().to_representation(instance)
        if rep.get("interview") == "":
            rep.pop("interview")
        return rep


class CompanySerializer(CustomModelSerializer):
    jobs_posted = serializers.ReadOnlyField()
    vacancies_count = serializers.ReadOnlyField()
    total_employees = serializers.ReadOnlyField()

    def to_internal_value(self, data):
        import copy

        copied_data = copy.deepcopy(data)
        if type(copied_data.get("document")) == str:
            copied_data.pop("document")
        return super().to_internal_value(copied_data)

    def create(self, validated_data):
        instance = super().create(validated_data)

        Notification.create(
            "add_company",
            {
                "company_name": instance.name,
                "company_id": instance.id,
            },
        )
        return instance

    class Meta:
        model = Company
        fields = "__all__"


class HomeCompanySerializer(CustomModelSerializer):
    class Meta:
        model = Company
        fields = ["id", "name", "logo"]


class CompanyDetailSerializer(CustomModelSerializer):
    # recruiter = UserListSerializer(read_only=True)
    jobs_posted = serializers.ReadOnlyField()
    # jobs = JobListSerializer(source="recruiter.approved_jobs", many=True, read_only=True)
    jobs = serializers.SerializerMethodField()
    approved_jobs_count = serializers.ReadOnlyField()

    def get_jobs(self, instance):
        request = self.context.get('request')
        user = request.user if request else None
        if user and user.id and user.listing_manpower is None:
            jobs = instance.jobs.filter(visibility="Post", approval_status="Approved")
        else:
            jobs = instance.jobs.filter(approval_status="Approved") 
        return JobListSerializer(jobs, many=True).data
    class Meta:
        model = Company
        exclude = ["created_at", "updated_at"]


class SkillSerializer(CustomModelSerializer):
    class Meta:
        model = Skill
        fields = ["id", "name"]


class NotificationSerializer(CustomModelSerializer):
    is_read = serializers.SerializerMethodField()

    def get_is_read(self, instance):
        request = self.context.get("request")
        if request and hasattr(request, "user") and request.user.is_authenticated:
            user = request.user
            return instance.read_by.filter(id=user.id).exists()
        return False

    class Meta:
        model = Notification
        fields = [
            "id",
            "heading",
            "body",
            "notification_event",
            "notification_gap",
            "notice_delivery_gap",
            "created_at",
            "link",
            "is_read",
            "extra_data",
        ]

    def to_representation(self, instance):
        rep = super().to_representation(instance)
        if rep.get("extra_data") == "":
            rep["extra_data"] = {}
        return rep
    
class JobStageSerializer(CustomModelSerializer):
    class Meta:
        model  = JobStage
        fields = ["order", "name", "stage_data"]
