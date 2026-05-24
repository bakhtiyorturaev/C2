import logging
from django.utils import timezone

logger = logging.getLogger("apps")


def calculate_risk_score(gpa, absence_count, late_count):
    """
    Risk formulasi:
    Risk = (3 - GPA) * 0.5 + (absence * 0.3) + (late * 0.2)
    """
    risk_score = ((3 - gpa) * 0.5) + (absence_count * 0.3) + (late_count * 0.2)
    return round(risk_score, 2)


def log_audit(message):
    audit_logger = logging.getLogger("audit")
    audit_logger.info(message)


def today():
    return timezone.now().date()