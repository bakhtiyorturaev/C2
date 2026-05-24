from django.shortcuts import render, redirect
from django.contrib.auth import logout, update_session_auth_hash
from django.contrib.auth.decorators import login_required
from django.core.exceptions import PermissionDenied

from .forms import LoginForm, UserUpdateForm
from .services import login_user
from .selectors import (
    build_student_dashboard_context,
    build_teacher_dashboard_context,
    get_dashboard_route,
)
from django.contrib import messages


def login_view(request):
    form = LoginForm(request, data=request.POST or None)

    if request.method == "POST" and form.is_valid():
        response = login_user(request, form)
        if response:
            return response

    return render(request, "accounts/login.html", {"form": form})


@login_required
def logout_view(request):
    logout(request)
    return redirect("login")


@login_required
def profile_view(request):
    active_tab = request.GET.get("tab", "profile")
    if active_tab not in {"profile", "details", "settings"}:
        active_tab = "profile"

    form = UserUpdateForm(request.POST or None, instance=request.user)

    if request.method == "POST":
        active_tab = request.POST.get("tab", "profile")
        if form.is_valid():
            user = form.save()
            if form.cleaned_data.get("new_password1"):
                update_session_auth_hash(request, user)
                messages.success(request, "Profil ma'lumotlari va parol yangilandi.")
            else:
                messages.success(request, "Profil ma'lumotlari yangilandi.")
            return redirect(f"{request.path}?tab={active_tab}")
        messages.error(request, "Ma'lumotlarni saqlashda xatolik yuz berdi.")

    return render(
        request,
        "accounts/profile.html",
        {
            "profile_form": form,
            "active_tab": active_tab,
        },
    )


@login_required
def dashboard_home(request):
    return redirect(get_dashboard_route(request.user))


@login_required
def student_dashboard(request):
    if request.user.role != "student":
        return redirect(get_dashboard_route(request.user))

    return render(
        request,
        "dashboard/student_dashboard.html",
        build_student_dashboard_context(
            request.user,
            attendance_view=request.GET.get("attendance_view", "month"),
        ),
    )


@login_required
def teacher_dashboard(request):
    if request.user.role != "teacher":
        return redirect(get_dashboard_route(request.user))

    return render(request, "dashboard/teacher_dashboard.html", build_teacher_dashboard_context(request.user))


@login_required
def user_list(request):
    """Barcha foydalanuvchilar ro'yxati (admin uchun)."""
    if not request.user.is_admin:
        raise PermissionDenied

    return redirect("/admin/accounts/user/")
