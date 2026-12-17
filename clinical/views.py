from django.db import IntegrityError
from django.shortcuts import get_object_or_404

from rest_framework.views import APIView
from rest_framework.response import Response
from rest_framework import status
from rest_framework.permissions import IsAuthenticated

from appointments.models import Appointment
from .models import AppointmentSlip, SlipPrintEvent
from .permissions import CanCreateAppointmentSlip, CanRetrieveAppointmentSlip
from .services import issue_appointment_slip




class AppointmentCreateSlipAPIView(APIView):
    permission_classes = [IsAuthenticated, CanRetrieveAppointmentSlip]

    def post(self, request):
        pass




