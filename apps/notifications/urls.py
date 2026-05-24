from django.urls import path
from .views import notification_list, mark_as_read

urlpatterns = [
    path("",          notification_list, name="notification_list"),
    path("<int:pk>/read/", mark_as_read, name="notification_read"),
]
