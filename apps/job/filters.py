from django.db.models import Q, Count
from django.utils import timezone
from django_filters import rest_framework as filters

from .models import Company, Job, JobApplication


class JobFilterSet(filters.FilterSet):
    experience = filters.CharFilter(
        method="filter_experience",
        label="Experience",
    )
    job_type = filters.CharFilter(method="filter_job_type", label="Job Type")
    location = filters.CharFilter(method="filter_location", label="Location")
    investment = filters.CharFilter(method="filter_investment", label="Investment")
    created = filters.CharFilter(method="filter_date", label="Date Posted")
    applying_period = filters.CharFilter(
        method="filter_applying_period", label="Applying Period"
    )
    status = filters.CharFilter(method="filter_status", label="Approval Status")
    source = filters.CharFilter(method="filter_source", label="Source")
    visibility = filters.CharFilter(method="filter_visibility",  label="Visibility")

    def filter_source(self, queryset, name, value):
        if value == "applicants":
            return queryset.annotate(applications_count=Count("applications")).order_by(
                "-applications_count", "-id"
            )
        return queryset

    def filter_status(self, queryset, name, value):
        return queryset.filter(approval_status__iexact=value)

    def filter_applying_period(self, queryset, name, value):
        return queryset.filter(months_to_process__lte=value)

    def filter_investment(self, queryset, name, value):
        min, max = value.split(",")
        if min and max:
            return queryset.filter(
                initial_investment__gte=min, initial_investment__lte=max
            )
        return queryset

    def filter_date(self, queryset, name, value):
        now = timezone.now()
        if value == "anytime":
            return queryset
        elif value == "pastMonth":
            end_time = now.date()
            start_time = (now - timezone.timedelta(days=30)).date()
            return queryset.filter(created_at__date__range=[start_time, end_time])
        elif value == "pastWeek":
            end_time = now.date()
            start_time = (now - timezone.timedelta(days=7)).date()
            return queryset.filter(created_at__date__range=[start_time, end_time])
        elif value == "past24Hrs":
            end_time = now
            start_time = now - timezone.timedelta(days=1)
            return queryset.filter(created_at__range=[start_time, end_time])
        return queryset

    def filter_location(self, queryset, name, value):
        return queryset.filter(
            Q(company_location__icontains=value) | Q(country__icontains=value)
        )

    def filter_experience(self, queryset, name, value):
        experiences = value.split(",")
        if len(experiences) == 1:
            return queryset.filter(experience_required__iexact=value)
        return queryset.filter(experience_required__in=experiences)

    def filter_job_type(self, queryset, name, value):
        job_types = value.split(",")
        if len(job_types) == 1:
            return queryset.filter(employment_type__iexact=value)
        return queryset.filter(employment_type__in=job_types)
    
    def filter_visibility(self, queryset, name, value):
        return queryset.filter(visibility__iexact=value)

    class Meta:
        model = Job
        fields = ["experience", "created", "investment", "status", "source"]


class CompanyFilterSet(filters.FilterSet):
    location = filters.CharFilter(method="filter_location", label="Location")

    def filter_location(self, queryset, name, value):
        return queryset.filter(country__icontains=value)

    class Meta:
        model = Company
        fields = ["location"]


class UserJobApplicationFilterSer(filters.FilterSet):
    status = filters.CharFilter(method="filter_status", label="Status")

    def filter_status(self, queryset, name, value):
        if value == "Applied":
            # return queryset.filter(status__in=["Applied", "Approved"])
            return queryset
        return queryset.filter(status__iexact=value)

    class Meta:
        model = JobApplication
        fields = ["status"]
