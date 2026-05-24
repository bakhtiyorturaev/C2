from django.urls import path
from .views import (
    login_view,
    logout_view,
    profile_view,
    dashboard_home,
    student_dashboard,
    teacher_dashboard,
    user_list,
)
from django.views.generic import RedirectView

urlpatterns = [
    path("", RedirectView.as_view(url="/login/", permanent=False)),
    path("login/",      login_view,        name="login"),
    path("logout/",     logout_view,       name="logout"),
    path("profile/",    profile_view,      name="profile"),
    path("dashboard/",  dashboard_home,    name="dashboard_home"),
    path("student/dashboard/", student_dashboard, name="student_dashboard"),
    path("teacher/dashboard/", teacher_dashboard, name="teacher_dashboard"),
    path("users/",      user_list,         name="user_list"),
]
