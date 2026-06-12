from django_filters import rest_framework as filters


class DateRangeFilter(filters.Filter):
    def filter(self, qs, value):
        if value:
            start_date, end_date = value.split(",")
            field_name = self.field_name
            if field_name == "created_at":
                lookup = f"{self.field_name}__date__{self.lookup_expr}"
            else:
                lookup = f"{self.field_name}__{self.lookup_expr}"
            return qs.filter(**{lookup: [start_date, end_date]})
        return qs
