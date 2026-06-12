from django_filters import rest_framework as filters

from apps.job.models import JobApplication


class JobApplicationFilterSet(filters.FilterSet):
    location = filters.CharFilter(method="filter_location", label="Location")

    applying_country = filters.CharFilter(
        method="filter_applying_country", label="Applying Country"
    )
    stage = filters.CharFilter(method="filter_stage", label="Stage")
    education = filters.CharFilter(method="filter_education", label="Education")
    keyword = filters.CharFilter(method="filter_keyword", label="Keyword")
    candidate = filters.CharFilter(method="filter_candidate", label="Candidate")
    job_id = filters.CharFilter(method="filter_job_id", label="ID")
    job_title = filters.CharFilter(method = "filter_job_title", label="Job Title")
    
    def filter_job_title(self, queryset, name, value):
        return queryset.filter(job__title__icontains=value)

    def filter_job_id(self, queryset, name, value):
        return queryset.filter(job__id=value)

    def filter_candidate(self, queryset, name, value):
        return queryset.filter(applicant__full_name__icontains=value)

    def filter_keyword(self, queryset, name, value):
        # TODO: logic
        return queryset

    def filter_applying_country(self, queryset, name, value):
        return queryset.filter(job__country__iexact=value)

    def filter_location(self, queryset, name, value):
        return queryset.filter(job__location__icontains=value)

    def filter_stage(self, queryset, name, value):
        return queryset.filter(application_stage__current_stage__iexact=value)

    def filter_education(self, queryset, name, value):
        # TODO: refactor
        return queryset.filter(applicant__educations__icontains=value)

    class Meta:
        model = JobApplication
        fields = ["location", "applying_country"]
