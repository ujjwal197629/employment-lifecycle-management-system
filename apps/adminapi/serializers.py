import copy
import json

from django.conf import settings
from django.db import transaction
from rest_framework import serializers

from apps.applications.models import Medical
from apps.applications.serializers import (
    InterviewStageListSerializer,
    MedicalSerializer,
    OrientationSerializer,
    PoliceReportSerializer,
    ShramSerializer,
    TicketSerializer,
)
from apps.job.models import (
    Company,
    Job,
    JobApplication,
    JobStage,
    Notification,
    Qualification,
    Skill,
)
from apps.job.serializers import SkillSerializer
from apps.users.models import User
from apps.users.serializers import (
    EducationSerializer,
    ExperienceSerializer,
    LanguageSerializer,
    UserProfileSerializer,
)
from core.libs.serializers import CustomModelSerializer

from .models import Interview


class SkillSerializer(CustomModelSerializer):
    class Meta:
        model = Skill
        fields = ["name"]


class QualificationSerializer(CustomModelSerializer):
    class Meta:
        model = Qualification
        fields = ["name"]


class CompanySerializer(CustomModelSerializer):
    class Meta:
        model = Company
        fields = ["id", "name", "country", "address"]


class CompanyUpdateSerializer(CustomModelSerializer):
    class Meta:
        model = Company
        fields = [
            "name",
            "registered_date",
            "email",
            "phone_number",
            "address",
            "website",
            "facebook",
            "instagram",
            "linkedin",
            "bio",
        ]


class CompanyVerificationSerializer(CustomModelSerializer):
    class Meta:
        model = Company
        fields = [
            "name",
            "registered_date",
            "phone_number",
            "permission_number",
            "address",
            "proprietor_name",
            "proprietor_address",
            "proprietor_phone_number",
            "document",
        ]

    def to_internal_value(self, data):
        copied_data = copy.deepcopy(data)
        if type(copied_data.get("document")) == str:
            copied_data.pop("document")
        return super().to_internal_value(copied_data)


class JobCreateSerializer(CustomModelSerializer):

    skills = serializers.ListField(child=serializers.CharField(), write_only=True)
    qualifications = serializers.ListField(
        child=serializers.CharField(), write_only=True
    )
    stages = serializers.ListField(child=serializers.CharField(), write_only=True)

    class Meta:
        model = Job

        fields = [
            "title",
            "company_name",
            "country",
            "company_location",
            "job_location",
            "working_hours",
            "salary_offered",
            "months_to_process",
            "description",
            "experience_required",
            "skills",
            "qualifications",
            "total_available_positions",
            "job_document",
            "free_ticket",
            "free_visa",
            "overtime_available",
            "initial_investment",
            "lot_number",
            "lot_approved_date",
            "contract_period",
            "is_food_available",
            "is_accomodation_available",
            "preferred_gender",
            "visibility",
            "stages",
        ]
        extra_kwargs = {
            "stages": {"required": False},
        }

    def to_internal_value(self, data):
        copied_data = copy.deepcopy(data)
        if type(copied_data.get("job_document")) == str:
            copied_data.pop("job_document")
        return super().to_internal_value(copied_data)

    def create(self, validated_data):
        stages_data = json.loads(validated_data.pop("stages", None)[0])
        skills_data = json.loads(validated_data.pop("skills", None)[0])
        qualifications_data = json.loads(validated_data.pop("qualifications", None)[0])
        user = self.context["request"].user
        with transaction.atomic():
            job = Job.objects.create(
                **validated_data, created_by=user, company=user.company
            )

            for skill_name in skills_data:
                # TODO
                skill, created = Skill.objects.get_or_create(name=skill_name)
                job.skills.add(skill)

            for qualification_name in qualifications_data:
                # TODO not confirm
                qualification, created = Qualification.objects.get_or_create(
                    name=qualification_name
                )
                job.qualifications.add(qualification)

            for index, stage_name in enumerate(stages_data):
                JobStage.objects.create(
                    job=job, name=stage_name, order=index + 1, stage_data={}
                )
        # Notification.create(
        #     "add_job",
        #     {
        #         "job_title": job.title,
        #         "manpower": job.created_by.company.name,
        #         "job_id": job.id,
        #     },
        # )
        # import ipdb; ipdb.set_trace()
        return job

    def to_representation(self, instance):
        rep = super().to_representation(instance)
        rep["skills"] = [x.name for x in instance.skills.all()]
        rep["qualifications"] = [x.name for x in instance.qualifications.all()]
        rep["stages"] = [
            {"order": stage.order, "name": stage.name, "stage_data": stage.stage_data}
            for stage in instance.stages.order_by("order").all()
        ]
        return rep


class JobUpdateSerializer(CustomModelSerializer):
    stages = serializers.ListField(child=serializers.CharField(), write_only=True)
    skills = serializers.ListField(child=serializers.CharField(), write_only=True)
    qualifications = serializers.ListField(
        child=serializers.CharField(), write_only=True
    )

    def to_internal_value(self, data):
        copied_data = copy.deepcopy(data)
        if type(copied_data.get("job_document")) == str:
            copied_data.pop("job_document")
        return super().to_internal_value(copied_data)

    class Meta:
        model = Job
        fields = [
            "title",
            "company_name",
            "country",
            "company_location",
            "job_location",
            "working_hours",
            "salary_offered",
            "months_to_process",
            "description",
            "experience_required",
            "skills",
            "qualifications",
            "total_available_positions",
            "job_document",
            "free_ticket",
            "free_visa",
            "overtime_available",
            "initial_investment",
            "lot_number",
            "lot_approved_date",
            "contract_period",
            "is_food_available",
            "is_accomodation_available",
            "preferred_gender",
            "visibility",
            "stages",
        ]
        extra_kwargs = {"job_document": {"validators": []}}

    def update(self, instance, validated_data):
        new_stages_data = json.loads(validated_data.pop("stages", None)[0])
        current_stages = {stage.name: stage for stage in instance.stages.all()}
        skills_data = json.loads(validated_data.pop("skills", None)[0])
        qualifications_data = json.loads(validated_data.pop("qualifications", None)[0])

        with transaction.atomic():
            for attr, value in validated_data.items():
                setattr(instance, attr, value)
            instance.save()

            if skills_data is not None:
                instance.skills.clear()
                for skill_name in skills_data:
                    skill, created = Skill.objects.get_or_create(name=skill_name)
                    instance.skills.add(skill)

            if qualifications_data is not None:
                instance.qualifications.clear()
                for qualification_name in qualifications_data:
                    qualification, created = Qualification.objects.get_or_create(
                        name=qualification_name
                    )
                    instance.qualifications.add(qualification)

            existing_stages = {stage.name: stage for stage in instance.stages.all()}
            new_stage_names_set = set(new_stages_data)
            for index, stage_name in enumerate(new_stages_data):
                if stage_name in existing_stages:
                    stage = existing_stages.pop(stage_name)
                    if stage.order != index + 1:
                        stage.order = index + 1
                        stage.save()
                else:
                    JobStage.objects.create(
                        job=instance, name=stage_name, order=index + 1, stage_data={}
                    )
            for stage in existing_stages.values():
                stage.delete()
        # Notification.create(
        #     "update_job",
        #     {
        #         "job_title": instance.title,
        #         "manpower": instance.created_by.company.name,
        #         "job_id": instance.id,
        #     },
        # )

        return instance


class JobSerializer(CustomModelSerializer):
    class Meta:
        model = Job
        fields = ["id", "title"]


class ApplicantSerializer(CustomModelSerializer):
    educations = EducationSerializer(many=True)
    experiences = ExperienceSerializer(many=True)
    skills = SkillSerializer(many=True)
    languages = LanguageSerializer(many=True)

    class Meta:
        model = User
        fields = [
            "id",
            "email",
            "phone_number",
            "full_name",
            "educations",
            "experiences",
            "cv",
            "home_address",
            "skills",
            "languages",
            "profile_picture",
            "date_of_birth",
            "home_address",
            "gender",
            "country",
        ]

    def create(self, validated_data):
        application = validated_data.pop("application")

        application.status = "Interview"

        application.save()
        return Interview.objects.create(application=application, **validated_data)


class JobApplicationSerializer(CustomModelSerializer):
    applicant = UserProfileSerializer()
    job = JobSerializer()
    medical = MedicalSerializer(read_only=True)
    interview = InterviewStageListSerializer(read_only=True)
    shram = ShramSerializer(read_only=True)
    orientation = OrientationSerializer(read_only=True)
    ticket = TicketSerializer(read_only=True)
    police_report = PoliceReportSerializer(read_only=True)

    class Meta:
        model = JobApplication
        fields = [
            "id",
            "applicant",
            "job",
            "status",
            "applied_date",
            "current_stage",
            "applying_country",
            "has_interview",
            "medical",
            "interview",
            "police_report",
            "shram",
            "orientation",
            "ticket",
        ]

    def create(self, validated_data):
        application = validated_data.pop("application")
        application.status = "Interview"
        application.save()
        return Interview.objects.create(application=application, **validated_data)

    def to_representation(self, instance):
        ret = super().to_representation(instance)
        if ret["has_interview"] == "":
            ret["has_interview"] = False
        return ret


class ScheduleInterviewSerializer(CustomModelSerializer):
    class Meta:
        model = Interview
        fields = "__all__"

    def create(self, validated_data):
        company = self.context["request"].user.company
        validated_data["company"] = company
        instance = super().create(validated_data)
        application = validated_data.pop("application")
        application.status = "Interview"
        application.save()
        application.application_stage.current_stage = "Interview"
        application.application_stage.save()

        # TODO: create notification
        Notification.create(
            "interview_schedule",
            {
                "job_title": application.job.title,
                "application_id": application.id,
                "manpower": instance.scheduled_by.company.name,
                "interview_type": instance.interview_type,
                "interview_date": instance.interview_date,
                "interview_time": instance.interview_time,
            },
        )
        return instance


class InterviewSerializer(CustomModelSerializer):
    application = JobApplicationSerializer(read_only=True)

    class Meta:
        model = Interview
        fields = [
            "id",
            "application",
            "interview_date",
            "interview_time",
            "interview_type",
            "phone_number",
            "email",
            "location",
            "link",
        ]

        def create(self, validated_data):
            instance = super().create(validated_data)
            application = validated_data.pop("application")
            application.status = "Interview"
            # TODO: create notification
            application.save()
            return Interview.objects.create(application=application, **validated_data)


class InterviewListSerialzier(CustomModelSerializer):
    applicant_name = serializers.SerializerMethodField()

    def get_applicant_name(self, instance):
        return instance.application.applicant.full_name

    class Meta:
        model = Interview
        fields = ["id", "applicant_name", "interview_date", "interview_time", "status"]


class JobMedicalInfoSerializer(serializers.Serializer):
    medical_date = serializers.DateField()
    website_link = serializers.URLField()
    cost = serializers.FloatField()
    queries_contact_number = serializers.CharField(max_length=16)
    medical_provided_by_manpower = serializers.BooleanField(required=False)
    service = serializers.CharField(
        max_length=1000, required=False, allow_blank=True
    )  # location
    service_contact_number = serializers.CharField(
        max_length=16, required=False, allow_blank=True
    )


class JobPolicReportInfoSerializer(serializers.Serializer):
    official_link = serializers.URLField()


class JobShramInfoSerializer(serializers.Serializer):
    job_position = serializers.CharField(max_length=255)
    company_name = serializers.CharField(max_length=255)
    investment_required = serializers.FloatField()
    job_salary = serializers.FloatField()
    working_hours = serializers.FloatField()


class JobOrientationInfoSerializer(serializers.Serializer):
    venue = serializers.CharField(max_length=1000)
    date = serializers.DateField()
    time = serializers.TimeField()


class JobTicketInfoSerializer(serializers.Serializer):
    receiving_time = serializers.TimeField()
    receiving_date = serializers.DateField()
    receiving_address = serializers.CharField(max_length=1000)


class JobStageDataReadSerializer(serializers.Serializer):
    #
    pass


class JobInterviewInfoSerializer(CustomModelSerializer):
    class Meta:
        model = Interview
        fields = [
            "message",
            "interview_date",
            "interview_time",
            "interview_type",
            "location",
            "phone_number",
            "email",
            "link",
        ]
