from apps.adminapi.models import Interview
from apps.applications.models import Medical, Orientation, PoliceReport, Shram, Ticket
from apps.superadmin.models import ActivityLog
from core.libs.serializers import CustomModelSerializer
from rest_framework import serializers
class ActivityLogSerializer(CustomModelSerializer):
    link = serializers.SerializerMethodField()
    job_id = serializers.SerializerMethodField()
    application_id = serializers.SerializerMethodField()

    class Meta:
        model = ActivityLog
        fields = [
            "id",
            "user",
            "action",
            "model_name",
            "object_id",
            "description",
            "date",
            "time",
            "link",
            "job_id",
            "application_id",
        ]
        read_only_fields = ["id", "date", "time"]

    def get_link(self, obj):
        return self.get_link_or_ids(obj).get("link")

    def get_job_id(self, obj):
        return self.get_link_or_ids(obj).get("job_id")

    def get_application_id(self, obj):
        return self.get_link_or_ids(obj).get("application_id")

    def get_link_or_ids(self, obj):
        response = {
            "link": None,
            "job_id": None,
            "application_id": None
        }
        
        if obj.model_name == "Job":
            if obj.action in ["Created Job", "Updated Job"]:
                response["link"] = f"/jobs/{obj.object_id}"
            else:
                response["job_id"] = obj.object_id
        
        elif obj.model_name == "Medical":
            medical = Medical.objects.get(id=obj.object_id)
            response["application_id"] = medical.application.id
            response["job_id"] = medical.application.job.id if medical.application.job else None
        
        elif obj.model_name == "Shram":
            shram = Shram.objects.get(id=obj.object_id)
            response["application_id"] = shram.application.id
            response["job_id"] = shram.application.job.id if shram.application.job else None
        
        elif obj.model_name == "Interview":
            interview = Interview.objects.get(id=obj.object_id)
            response["application_id"] = interview.application.id
            response["job_id"] = interview.application.job.id if interview.application.job else None

        elif obj.model_name == "PoliceReport":
            police_report = PoliceReport.objects.get(id=obj.object_id)
            response["application_id"] = police_report.application.id
            response["job_id"] = police_report.application.job.id if police_report.application.job else None
        
        elif obj.model_name == "Orientation":
            orientation = Orientation.objects.get(id=obj.object_id)
            response["application_id"] = orientation.application.id
            response["job_id"] = orientation.application.job.id if orientation.application.job else None
        
        elif obj.model_name == "Ticket":
            ticket = Ticket.objects.get(id=obj.object_id)
            response["application_id"] = ticket.application.id
            response["job_id"] = ticket.application.job.id if ticket.application.job else None
        
        elif obj.model_name == "Visitor":
            response["link"] = f"/visitors/{obj.object_id}"

        return response

