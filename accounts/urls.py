from django.urls import path
from rest_framework.routers import DefaultRouter

from . import views
from .viewsjwt import LoginView, LogoutView, RefreshView



urlpatterns = [
    # cookie jwt authentication
    path("auth/login/", LoginView.as_view()),
    path("auth/refresh/", RefreshView.as_view()),
    path("auth/logout/", LogoutView.as_view()),

    path("register/", views.UserCreateAPIView.as_view(), name="register"),
    path("login/", views.LoginGenericAPIView.as_view(), name="login"),
    path("logout/", views.LogoutAPIView.as_view(), name="logout"),
    path("change-password/", views.ChangePasswordAPIView.as_view(), name="change-password"),
    path("token-auth/", views.CustomAuthToken.as_view()),
    path("staff/", views.StaffCreateGenericAPIView.as_view(), name="staff-create"),
    path("staff/verify-email/", views.StaffEmailVerificationAPIView.as_view(), name="verify-staff-email"),
    path("patients/", views.PatientListCreateAPIView.as_view(), name="patients"),
    path("patients/<str:patient_id>/", views.PatientRetrieveUpdateAPIView.as_view(), name="patient-details"),
    path("patients/<str:patient_id>/picture/", views.PatientPictureUpdateAPIView.as_view(), name="patient-picture"),
]

router = DefaultRouter()
router.register("doctors", views.DoctorModelViewSet)
router.register("nurses", views.NurseModelViewSet)
router.register("receptionists", views.ReceptionistModelViewSet)

urlpatterns += router.urls