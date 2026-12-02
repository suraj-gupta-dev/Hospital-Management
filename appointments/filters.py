from django_filters import FilterSet, DateFilter, CharFilter


from .models import Appointment



class AppointmentFilter(FilterSet):
    department_name = CharFilter(field_name="department__name", lookup_expr="iexact")

    class Meta:
        model = Appointment
        fields = {
            "patient": ["exact"],
            "doctor": ["exact"],
            "appointment_date": ["exact", "lte", "gte", "lt", "gt"],
            "department": ["exact", "in"],
            "status": ["exact", "iexact", "in"],
            "appointment_type": ["iexact"]
        }
