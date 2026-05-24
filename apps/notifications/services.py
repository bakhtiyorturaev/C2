from core.utils import log_audit
from .models import Notification


def create_notification(user, title, message, notification_type="system"):
    notification = Notification.objects.create(
        user=user,
        title=title,
        message=message,
        notification_type=notification_type
    )

    log_audit(
        f"NOTIFICATION CREATED | user_id={user.id} | type={notification_type}"
    )

    return notification


def mark_notification_as_read(notification):
    notification.is_read = True
    notification.save(update_fields=["is_read"])


def get_unread_notifications(user):
    return user.notifications.filter(is_read=False)