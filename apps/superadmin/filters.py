from django_filters import rest_framework as filters
from .models import ActivityLog

class ActivityLogFilter(filters.FilterSet):
    username = filters.CharFilter(field_name='user__username', label="Username", lookup_expr="icontains")
    start_date = filters.DateFilter(field_name="date", lookup_expr="gte", label="Start Date")
    end_date = filters.DateFilter(field_name="date", lookup_expr="lte", label="End Date")
    
    class Meta:
        model =  ActivityLog
        fields = ['username', 'start_date', 'end_date']
        
    