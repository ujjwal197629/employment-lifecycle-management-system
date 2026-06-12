from apps.adminapi.models import Interview
from apps.applications.models import Medical, Orientation, PoliceReport, Shram, Ticket
from core.libs.serializers import CustomModelSerializer
from rest_framework import serializers


class MedicalSerializer(CustomModelSerializer):
    status = serializers.CharField(read_only=True)
    medical_document = serializers.FileField(read_only=True)

    class Meta:
        model = Medical
        fields = [
            "id",
            "medical_date",
            "website_link",
            "cost",
            "medical_provided_by_manpower",
            "service",
            "queries_contact_number",
            "service_contact_number",
            "status",
            "medical_document"
        ]


class MedicalDocumentSerializer(CustomModelSerializer):
    class Meta:
        model = Medical
        fields = ["medical_document"]


class ShramSerializer(CustomModelSerializer):
    status = serializers.CharField(read_only=True)
    shram_document = serializers.FileField(read_only=True)
    class Meta:
        model = Shram
        fields = [
            "id",
            "job_position",
            "company_name",
            "investment_required",
            "job_salary",
            "working_hours",
            "status",
            "shram_document"
        ]


class ShramDocumentSerializer(CustomModelSerializer):
    class Meta:
        model = Shram
        fields = ["shram_document"]


class PoliceReportSerializer(CustomModelSerializer):
    status = serializers.CharField(read_only=True)
    police_report_document = serializers.FileField(read_only=True)
    class Meta:
        model = PoliceReport
        fields = ["id", "official_link", "status", "police_report_document"]


class PoliceReportDocumentSerializer(CustomModelSerializer):
    class Meta:
        model = PoliceReport
        fields = ["police_report_document"]


class TicketSerializer(CustomModelSerializer):
    status = serializers.CharField(read_only=True)
    ticket = serializers.FileField(read_only=True)
    class Meta:
        model = Ticket
        fields = [
            "id",
            "receiving_date",
            "receiving_time",
            "receiving_address",
            "status",
            "ticket"
        ]


class TicketDocumentSerializer(CustomModelSerializer):
    class Meta:
        model = Ticket
        fields = ["ticket"]


class OrientationSerializer(CustomModelSerializer):
    status = serializers.CharField(read_only=True)
    orientation_document = serializers.FileField(read_only=True)
    class Meta:
        model = Orientation
        fields = ["id", "venue", "date", "time", "status", "orientation_document"]


class OrientationDocumentSerializer(CustomModelSerializer):
    class Meta:
        model = Orientation
        fields = ["orientation_document"]


class InterviewStageListSerializer(CustomModelSerializer):
    status = serializers.CharField(read_only=True)

    class Meta:
        model = Interview
        fields = [
            "id",
            "message",
            "interview_date",
            "interview_time",
            "interview_type",
            "location",
            "phone_number",
            "email",
            "status",
            "link"
        ]
