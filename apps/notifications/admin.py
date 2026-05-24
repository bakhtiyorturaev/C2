from django.contrib import admin
from django.utils.html import format_html

from config.settings import ADMIN_PER_PAGE
from .models import Notification


@admin.register(Notification)
class NotificationAdmin(admin.ModelAdmin):
    def get_queryset(self, request):
        return super().get_queryset(request)

    list_display = (
        "title",
        "user",
        "notification_type",
        "colored_status",
        "created_at",
    )

    list_filter = (
        "notification_type",
        "is_read",
        "created_at",
    )

    search_fields = (
        "title",
        "message",
        "user__username",
        "user__first_name",
        "user__last_name",
    )

    date_hierarchy = "created_at"
    autocomplete_fields = ("user",)
    ordering = ("-created_at",)
    list_per_page = ADMIN_PER_PAGE

    def colored_status(self, obj):
        if obj.is_read:
            return format_html(
                '<span style="color:green; font-weight:bold;">{}</span>',
                "O'qildi"
            )
        return format_html(
            '<span style="color:red; font-weight:bold;">{}</span>',
            "Yangi"
        )

    colored_status.short_description = "Status"