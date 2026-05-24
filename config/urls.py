
from django.contrib import admin
from django.urls import path, include

urlpatterns = [
    path('admin/',          admin.site.urls),
    path("",                include("apps.accounts.urls")),
    path("academics/",      include("apps.academics.urls")),
    path("notifications/",  include("apps.notifications.urls")),
]
