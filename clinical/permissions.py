from rest_framework.permissions import BasePermission, SAFE_METHODS



class CanCreateAppointmentSlip(BasePermission):
    """
    Only Hospital Admin and Receptionist can issue appointment slips.
    """

    allowed_roles = {"HA", "REC"}

    def has_permission(self, request, view):
        return (
            request.user.is_authenticated
            and request.user.role in  self.allowed_roles
        )


class CanRetrieveAppointmentSlip(BasePermission):
    """
    Hospital Admin and Receptionist can retrieve any slip.
    Patients can retrieve their own slips.
    """

    def has_permission(self, request, view):
        user = request.user
        if user.is_authenticated:
            if user.role in ["HA", "REC"]:
                return True
            if user.role == "PAT" and request.method in SAFE_METHODS:
                return True
        return False