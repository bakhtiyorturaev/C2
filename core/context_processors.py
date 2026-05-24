from django.utils import timezone


def shell_context(request):
    user = getattr(request, "user", None)
    unread_notifications = 0

    if user and user.is_authenticated:
        unread_notifications = user.notifications.filter(is_read=False).count()

    return {
        "shell_now": timezone.localtime(),
        "unread_notifications": unread_notifications,
    }
