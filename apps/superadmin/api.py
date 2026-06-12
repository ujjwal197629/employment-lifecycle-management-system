from rest_framework.viewsets import ReadOnlyModelViewSet
from rest_framework.filters import SearchFilter
from django_filters.rest_framework import DjangoFilterBackend
from apps.superadmin.filters import ActivityLogFilter
from apps.superadmin.models import ActivityLog
from apps.superadmin.serializers import ActivityLogSerializer
from core.libs.permission import IsAdminOrRecruiter
class ActivityLogViewSet(ReadOnlyModelViewSet):
    serializer_class = ActivityLogSerializer
    permission_classes = [IsAdminOrRecruiter]
    filter_backends = [DjangoFilterBackend, SearchFilter]
    filterset_class = ActivityLogFilter
    
    def get_queryset(self):
        company = self.request.user.company
        return ActivityLog.objects.filter(user__company=company, user__user_type="Recruiter").order_by('-date')