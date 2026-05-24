"""
accounts/services.py

Senior-level refactor:
- get_active_students endi StudentProfile qaytaradi (User emas),
  bu loyiha bo'ylab izchillik ta'minlaydi.
- select_related("user") bilan N+1 oldini olindi.
"""
from django.contrib import messages
from django.contrib.auth import authenticate, login
from django.shortcuts import redirect

from apps.accounts.models import User, StudentProfile
from apps.accounts.selectors import get_dashboard_route
from core.utils import log_audit


def redirect_by_role(user):
    return redirect(get_dashboard_route(user))


def login_user(request, form):
    user = authenticate(
        request,
        username=form.cleaned_data["username"],
        password=form.cleaned_data["password"],
    )

    if user:
        login(request, user)
        log_audit(f"LOGIN SUCCESS | user_id={user.id}")
        return redirect_by_role(user)

    messages.error(request, "Login yoki parol noto'g'ri.")
    return None


def get_users_by_role(role):
    return User.objects.filter(role=role)


def get_active_students():
    """
    Faqat faol talabalar.

    Eski versiya: User qaytarardi — loyihada StudentProfile kutilaydi.
    Yangi versiya: StudentProfile queryset, select_related bilan.
    """
    return (
        StudentProfile.objects
        .filter(status="active")
        .select_related("user", "group", "major")
    )
