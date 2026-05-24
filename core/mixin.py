from django.core.exceptions import PermissionDenied
from django.contrib.auth.mixins import LoginRequiredMixin


class RoleRequiredMixin(LoginRequiredMixin):
    allowed_roles = []

    def dispatch(self, request, *args, **kwargs):
        if request.user.role not in self.allowed_roles:
            raise PermissionDenied("You do not have permission to access this page.")
        return super().dispatch(request, *args, **kwargs)


class AdminRequiredMixin(RoleRequiredMixin):
    allowed_roles = ['admin']


class StudentRequiredMixin(RoleRequiredMixin):
    allowed_roles = ['student']


class ObjectOwnerMixin:
    """
    Student faqat o‘z obyektini ko‘ra olishi uchun.
    View ichida self.get_object() bo‘lishi kerak.
    """

    def dispatch(self, request, *args, **kwargs):
        obj = self.get_object()
        if request.user.role == "student" and obj.user != request.user:
            raise PermissionDenied("You cannot access this object.")
        return super().dispatch(request, *args, **kwargs)