"""
core/constants.py

Senior-level refactor:
- TextChoices klasslari qo'shildi — string literallar o'rniga
  type-safe enum ishlatiladi.
- Mavjud string konstantalar saqlab qolindi (backward compatibility).
"""
from datetime import time

from django.db import models


# ──────────────────────────────────────────────
# TextChoices — type-safe enums
# ──────────────────────────────────────────────

class AttendanceStatus(models.TextChoices):
    PRESENT = "present", "Bor"
    ABSENT  = "absent",  "Yo'q"


class AttendanceAbsenceKind(models.TextChoices):
    EXCUSED = "excused", "Sababli"
    UNEXCUSED = "unexcused", "Sababsiz"


class WarningLevel(models.TextChoices):
    LOW    = "low",    "Low"
    MEDIUM = "medium", "Medium"
    HIGH   = "high",   "High"


class AppealStatus(models.TextChoices):
    NEW         = "yangi", "Yangi"
    IN_PROGRESS = "jarayonda", "Jarayonda"
    REJECTED    = "rad etildi", "Rad etildi"
    RESOLVED    = "hal qilindi", "Hal qilindi"


class StudentStatus(models.TextChoices):
    ACTIVE    = "active",    "Active"
    BLOCKED   = "blocked",   "Blocked"
    GRADUATED = "graduated", "Graduated"


class UserRole(models.TextChoices):
    ADMIN   = "admin",   "Admin"
    STUDENT = "student", "Student"
    TEACHER = "teacher", "Teacher"


class OrderStatus(models.TextChoices):
    PENDING   = "pending",   "Pending"
    COMPLETED = "completed", "Completed"
    EXPIRED   = "expired",   "Expired"


# ──────────────────────────────────────────────
# Legacy string constants (backward compatibility)
# ──────────────────────────────────────────────

ATTENDANCE_PRESENT = AttendanceStatus.PRESENT
ATTENDANCE_ABSENT  = AttendanceStatus.ABSENT

ATTENDANCE_STATUS = AttendanceStatus.choices

WARNING_LOW    = WarningLevel.LOW
WARNING_MEDIUM = WarningLevel.MEDIUM
WARNING_HIGH   = WarningLevel.HIGH

WARNING_LEVELS = WarningLevel.choices

APPEAL_STATUS_NEW         = AppealStatus.NEW
APPEAL_STATUS_IN_PROGRESS = AppealStatus.IN_PROGRESS
APPEAL_STATUS_REJECTED    = AppealStatus.REJECTED
APPEAL_STATUS_RESOLVED    = AppealStatus.RESOLVED

APPEAL_STATUS_CHOICES = AppealStatus.choices

# Risk thresholds
MIN_GPA_THRESHOLD = 2.5
ABSENCE_LIMIT     = 3
HIGH_RISK_SCORE   = 2.0

class Weekday(models.TextChoices):
    MONDAY    = "1", "Dushanba"
    TUESDAY   = "2", "Seshanba"
    WEDNESDAY = "3", "Chorshanba"
    THURSDAY  = "4", "Payshanba"
    FRIDAY    = "5", "Juma"
    SATURDAY  = "6", "Shanba"
    SUNDAY    = "7", "Yakshanba"


class LessonPair(models.TextChoices):
    PAIR_1 = "1", "1-juftlik"
    PAIR_2 = "2", "2-juftlik"
    PAIR_3 = "3", "3-juftlik"
    PAIR_4 = "4", "4-juftlik"
    PAIR_5 = "5", "5-juftlik"
    PAIR_6 = "6", "6-juftlik"
    PAIR_7 = "7", "7-juftlik"


LESSON_PAIR_ACADEMIC_HOURS = 2
SHORT_BREAK_MINUTES = 10
LONG_BREAK_MINUTES = 40
LONG_BREAK_AFTER_PAIR = LessonPair.PAIR_3

LESSON_PAIR_SCHEDULE = {
    LessonPair.PAIR_1: {
        "number": 1,
        "start": time(9, 0),
        "end": time(10, 20),
        "break_after_minutes": SHORT_BREAK_MINUTES,
        "academic_hours": LESSON_PAIR_ACADEMIC_HOURS,
    },
    LessonPair.PAIR_2: {
        "number": 2,
        "start": time(10, 30),
        "end": time(11, 50),
        "break_after_minutes": SHORT_BREAK_MINUTES,
        "academic_hours": LESSON_PAIR_ACADEMIC_HOURS,
    },
    LessonPair.PAIR_3: {
        "number": 3,
        "start": time(12, 0),
        "end": time(13, 20),
        "break_after_minutes": LONG_BREAK_MINUTES,
        "academic_hours": LESSON_PAIR_ACADEMIC_HOURS,
    },
    LessonPair.PAIR_4: {
        "number": 4,
        "start": time(14, 0),
        "end": time(15, 20),
        "break_after_minutes": SHORT_BREAK_MINUTES,
        "academic_hours": LESSON_PAIR_ACADEMIC_HOURS,
    },
    LessonPair.PAIR_5: {
        "number": 5,
        "start": time(15, 30),
        "end": time(16, 50),
        "break_after_minutes": SHORT_BREAK_MINUTES,
        "academic_hours": LESSON_PAIR_ACADEMIC_HOURS,
    },
    LessonPair.PAIR_6: {
        "number": 6,
        "start": time(17, 0),
        "end": time(18, 20),
        "break_after_minutes": SHORT_BREAK_MINUTES,
        "academic_hours": LESSON_PAIR_ACADEMIC_HOURS,
    },
    LessonPair.PAIR_7: {
        "number": 7,
        "start": time(18, 30),
        "end": time(19, 50),
        "break_after_minutes": 0,
        "academic_hours": LESSON_PAIR_ACADEMIC_HOURS,
    },
}


def _format_pair_time(value):
    return value.strftime("%H:%M")


def get_pair_time_label(pair_value, compact=False):
    pair_meta = LESSON_PAIR_SCHEDULE.get(str(pair_value))
    if not pair_meta:
        return ""

    separator = "-" if compact else " - "
    return f"{_format_pair_time(pair_meta['start'])}{separator}{_format_pair_time(pair_meta['end'])}"


def get_pair_end_time(pair_value):
    pair_meta = LESSON_PAIR_SCHEDULE.get(str(pair_value))
    return pair_meta["end"] if pair_meta else None


def get_lesson_pairs():
    rows = []
    for pair_value, pair_meta in LESSON_PAIR_SCHEDULE.items():
        rows.append(
            {
                "val": pair_value,
                "number": pair_meta["number"],
                "time": get_pair_time_label(pair_value, compact=True),
                "start": _format_pair_time(pair_meta["start"]),
                "end": _format_pair_time(pair_meta["end"]),
                "academic_hours": pair_meta["academic_hours"],
                "break_after_minutes": pair_meta["break_after_minutes"],
            }
        )
    return rows


PAIR_TIME_MAP = {
    pair_value: get_pair_time_label(pair_value)
    for pair_value in LESSON_PAIR_SCHEDULE
}
