import copy
from rest_framework.decorators import action
from rest_framework.response import Response
from rest_framework import status
from apps.applications.models import Medical, Orientation, PoliceReport, Shram, Ticket
from apps.applications.serializers import (
    MedicalDocumentSerializer,
    MedicalSerializer,
    OrientationDocumentSerializer,
    OrientationSerializer,
    PoliceReportDocumentSerializer,
    PoliceReportSerializer,
    ShramDocumentSerializer,
    ShramSerializer,
    TicketDocumentSerializer,
    TicketSerializer,
)
from core.libs.permission import IsAdminOrRecruiter
from core.libs.utils import advance_application_stage, log_activity
from core.libs.viewsets import CustomModelViewSet


class MedicalViewSet(CustomModelViewSet):
    serializer_class = MedicalSerializer
    permission_classes = [IsAdminOrRecruiter]
    
    def get_queryset(self):
        return Medical.objects.filter(company=self.request.user.company)

    def update(self, request, *args, **kwargs):
        medical = self.get_object()
        serializer = self.get_serializer(medical, data=request.data, partial=True)
        serializer.is_valid(raise_exception=True)
        log_activity(
            user=request.user,
            action="Updated medical",
            model_name="Medical",
            object_id=medical.id,
            description=f"{request.user.username} updated medical data for applicant {medical.application.applicant.full_name}"
        )

        self.perform_update(serializer)
        return Response(serializer.data)
        
    @action(detail=True, methods=["PATCH"], url_path="upload-document")
    def upload_document(self, request, pk=None):
        medical = self.get_object()
        medical_document = request.data.get("medical_document")
        if type(medical_document) == str:
            pass
        else:
            medical.medical_document = medical_document
            medical.save()
            log_activity(
            user=request.user,
            action="Uploaded medical",
            model_name="Medical",
            object_id=medical.id,
            description=f"{request.user.username} uploaded medical document for applicant {medical.application.applicant.full_name}"
            )
        serializer = MedicalDocumentSerializer(
            medical, context=self.get_serializer_context()
        )
        return Response(
            serializer.data,
            status=status.HTTP_200_OK,
        )

    @action(detail=True, methods=["PATCH"])
    def approve(self, request, pk, *args, **kwargs):
        medical = self.get_object()
        medical.status = "Passed"
        medical.save()
        advance_application_stage(medical)
        log_activity(
            user=request.user,
            action="Approved",
            model_name="Medical",
            object_id=medical.id,
            description=f"{request.user.username} approved medical for applicant {medical.application.applicant.full_name}"
        )
        return Response({"message": "Medical approved"}, status=200)

    @action(detail=True, methods=["PATCH"])
    def reject(self, request, pk, *args, **kwargs):
        medical = self.get_object()
        medical.status = "Failed"
        medical.save()
        medical.application.status = "Closed"
        medical.application.save()
        log_activity(
            user=request.user,
            action="Rejected",
            model_name="Medical",
            object_id=medical.id,
            description=f"{request.user.username} rejected medical for applicant {medical.application.applicant.full_name}"
        )
        return Response({"detail": "Medical Rejected"}, status=200)


class ShramViewSet(CustomModelViewSet):
    serializer_class = ShramSerializer
    permission_classes = [IsAdminOrRecruiter]

    def get_queryset(self):
        return Shram.objects.filter(company=self.request.user.company)
    
    def update(self, request, *args, **kwargs):
        shram = self.get_object()
        serializer = self.get_serializer(shram, data=request.data, partial=True)
        serializer.is_valid(raise_exception=True)
        log_activity(
            user=request.user,
            action="Updated shram",
            model_name="Shram",
            object_id=shram.id,
            description=f"{request.user.username} updated shram data for applicant {shram.application.applicant.full_name}"
        )

        self.perform_update(serializer)
        return Response(serializer.data)

    @action(detail=True, methods=["PATCH"], url_path="upload-document")
    def upload_document(self, request, pk=None):
        shram = self.get_object()
        shram_document = request.data.get("shram_document")
        if type(shram_document) == str:
            pass
        else:
            shram.shram_document = shram_document
            shram.save()
            log_activity(
            user=request.user,
            action="Uploaded shram",
            model_name="Shram",
            object_id=shram.id,
            description=f"{request.user.username} uploaded shram document for applicant {shram.application.applicant.full_name}"
            )
        serializer = ShramDocumentSerializer(
            shram, context=self.get_serializer_context()
        )
        return Response(
            serializer.data,
            status=status.HTTP_200_OK,
        )

    @action(detail=True, methods=["PATCH"])
    def approve(self, request, pk, *args, **kwargs):
        shram = self.get_object()
        shram.status = "Passed"
        shram.save()
        advance_application_stage(shram)
        log_activity(
            user=request.user,
            action="Approved",
            model_name="Shram",
            object_id=shram.id,
            description=f"{request.user.username} approved shram for applicant {shram.application.applicant.full_name}"
        )
        return Response({"message": "Shram approved"}, status=200)

    @action(detail=True, methods=["PATCH"])
    def reject(self, request, pk, *args, **kwargs):
        shram = self.get_object()
        shram.status = "Failed"
        shram.save()
        shram.application.status = "Closed"
        shram.application.save()
        log_activity(
            user=request.user,
            action="Rejected",
            model_name="Shram",
            object_id=shram.id,
            description=f"{request.user.username} rejected shram for applicant {shram.application.applicant.full_name}"
        )
        return Response({"detail": "Shram Rejected"}, status=200)


class PoliceReportViewSet(CustomModelViewSet):
    serializer_class = PoliceReportSerializer
    permission_classes = [IsAdminOrRecruiter]

    def get_queryset(self):
        return PoliceReport.objects.filter(company=self.request.user.company)

    def update(self, request, *args, **kwargs):
        police_report = self.get_object()
        serializer = self.get_serializer(police_report, data=request.data, partial=True)
        serializer.is_valid(raise_exception=True)
        log_activity(
            user=request.user,
            action="Updated police report",
            model_name="PoliceReport",
            object_id=police_report.id,
            description=f"{request.user.username} updated police report data for applicant {police_report.application.applicant.full_name}"
        )

        self.perform_update(serializer)
        return Response(serializer.data)
    
    @action(detail=True, methods=["PATCH"], url_path="upload-document")
    def upload_document(self, request, pk=None):
        police_report = self.get_object()
        police_report_document = request.data.get("police_report_document")
        if type(police_report_document) == str:
            pass
        else:
            police_report.police_report_document = police_report_document
            police_report.save()
            log_activity(
            user=request.user,
            action="Uploaded police report",
            model_name="PoliceReport",
            object_id=police_report.id,
            description=f"{request.user.username} uploaded police report document for applicant {police_report.application.applicant.full_name}"
            )
        serializer = PoliceReportDocumentSerializer(
            police_report, context=self.get_serializer_context()
        )
        return Response(
            serializer.data,
            status=status.HTTP_200_OK,
        )

    @action(detail=True, methods=["PATCH"])
    def approve(self, request, pk, *args, **kwargs):
        police_report = self.get_object()
        police_report.status = "Passed"
        police_report.save()
        advance_application_stage(police_report)
        log_activity(
            user=request.user,
            action="Approved",
            model_name="PoliceReport",
            object_id=police_report.id,
            description=f"{request.user.username} approved police report for applicant {police_report.application.applicant.full_name}"
        )
        return Response({"message": "Police report approved"}, status=200)

    @action(detail=True, methods=["PATCH"])
    def reject(self, request, pk, *args, **kwargs):
        police_report = self.get_object()
        police_report.status = "Failed"
        police_report.save()
        police_report.application.status = "Closed"
        police_report.application.save()
        log_activity(
            user=request.user,
            action="Rejected",
            model_name="PoliceReport",
            object_id=police_report.id,
            description=f"{request.user.username} rejected police report for applicant {police_report.application.applicant.full_name}"
        )
        return Response({"detail": "Police report Rejected"}, status=200)


class OrientationViewSet(CustomModelViewSet):
    serializer_class = OrientationSerializer
    permission_classes = [IsAdminOrRecruiter]

    def get_queryset(self):
        return Orientation.objects.filter(company=self.request.user.company)
    
    def update(self, request, *args, **kwargs):
        orientation = self.get_object()
        serializer = self.get_serializer(orientation, data=request.data, partial=True)
        serializer.is_valid(raise_exception=True)
        log_activity(
            user=request.user,
            action="Updated orientation",
            model_name="Orientation",
            object_id=orientation.id,
            description=f"{request.user.username} updated orientation data for applicant {orientation.application.applicant.full_name}"
        )

        self.perform_update(serializer)
        return Response(serializer.data)

    @action(detail=True, methods=["PATCH"], url_path="upload-document")
    def upload_document(self, request, pk=None):
        orientation = self.get_object()
        orientation_document = request.data.get("orientation_document")
        if type(orientation_document) == str:
            pass
        else:
            orientation.orientation_document = orientation_document
            orientation.save()
            log_activity(
            user=request.user,
            action="Uploaded orientation",
            model_name="Orientation",
            object_id=orientation.id,
            description=f"{request.user.username} uploaded orientation document for applicant {orientation.application.applicant.full_name}"
            )
        serializer = OrientationDocumentSerializer(
            orientation, context=self.get_serializer_context()
        )
        return Response(
            serializer.data,
            status=status.HTTP_200_OK,
        )

    @action(detail=True, methods=["PATCH"])
    def approve(self, request, pk, *args, **kwargs):
        orientation = self.get_object()
        orientation.status = "Passed"
        orientation.save()
        advance_application_stage(orientation)
        log_activity(
            user=request.user,
            action="Approved",
            model_name="Orientation",
            object_id=orientation.id,
            description=f"{request.user.username} approved orientation for applicant {orientation.application.applicant.full_name}"
        )
        return Response({"message": "Orientation approved"}, status=200)

    @action(detail=True, methods=["PATCH"])
    def reject(self, request, pk, *args, **kwargs):
        orientation = self.get_object()
        orientation.status = "Failed"
        orientation.save()
        orientation.application.status = "Closed"
        orientation.application.save()
        log_activity(
            user=request.user,
            action="Rejected",
            model_name="Orientation",
            object_id=orientation.id,
            description=f"{request.user.username} rejected orientation for applicant {orientation.application.applicant.full_name}"
        )
        return Response({"detail": "Orientation Rejected"}, status=200)


class TicketViewSet(CustomModelViewSet):
    serializer_class = TicketSerializer
    permission_classes = [IsAdminOrRecruiter]

    def get_queryset(self):
        return Ticket.objects.filter(company=self.request.user.company)
    
    def update(self, request, *args, **kwargs):
        ticket = self.get_object()
        serializer = self.get_serializer(ticket, data=request.data, partial=True)
        serializer.is_valid(raise_exception=True)
        log_activity(
            user=request.user,
            action="Updated ticket",
            model_name="Ticket",
            object_id=ticket.id,
            description=f"{request.user.username} updated ticket data for applicant {ticket.application.applicant.full_name}"
        )

        self.perform_update(serializer)
        return Response(serializer.data)

    @action(detail=True, methods=["PATCH"], url_path="upload-document")
    def upload_document(self, request, pk=None):
        instance = self.get_object()
        ticket = request.data.get("ticket")
        if type(ticket) == str:
            pass
        else:
            instance.ticket = ticket
            instance.save()
            log_activity(
            user=request.user,
            action="Uploaded ticket",
            model_name="Ticket",
            object_id=instance.id,
            description=f"{request.user.username} uploaded ticket document for applicant {instance.application.applicant.full_name}"
            )
            
        serializer = TicketDocumentSerializer(
            instance, context=self.get_serializer_context()
        )
        return Response(
            serializer.data,
            status=status.HTTP_200_OK,
        )

    @action(detail=True, methods=["PATCH"])
    def approve(self, request, pk, *args, **kwargs):
        ticket = self.get_object()
        ticket.status = "Passed"
        ticket.save()
        advance_application_stage(ticket)
        log_activity(
            user=request.user,
            action="Approved",
            model_name="Ticket",
            object_id=ticket.id,
            description=f"{request.user.username} approved ticket for applicant {ticket.application.applicant.full_name}"
        )
        return Response({"message": "Ticket approved"}, status=200)

    @action(detail=True, methods=["PATCH"])
    def reject(self, request, pk, *args, **kwargs):
        ticket = self.get_object()
        ticket.status = "Failed"
        ticket.save()
        ticket.application.status = "Closed"
        ticket.application.save()
        log_activity(
            user=request.user,
            action="Rejected",
            model_name="Ticket",
            object_id=ticket.id,
            description=f"{request.user.username} rejected ticket for applicant {ticket.application.applicant.full_name}"
        )
        return Response({"detail": "Ticket Rejected"}, status=200)
