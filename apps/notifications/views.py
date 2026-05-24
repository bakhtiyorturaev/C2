from django.shortcuts import render, get_object_or_404
from django.contrib.auth.decorators import login_required
from django.http import JsonResponse

from .models import Notification


@login_required
def notification_list(request):
    """Foydalanuvchining barcha bildirischnomalari."""
    notifications = Notification.objects.filter(
        user=request.user
    ).order_by("-created_at")

    # Mark all as read
    notifications.filter(is_read=False).update(is_read=True)

    return render(
        request,
        "notifications/notification_list.html",
        {"notifications": notifications},
    )


@login_required
def mark_as_read(request, pk):
    """Bitta bildirishnomani o'qilgan deb belgilash (AJAX)."""
    notif = get_object_or_404(Notification, pk=pk, user=request.user)
    notif.is_read = True
    notif.save(update_fields=["is_read"])
    return JsonResponse({"status": "ok"})
