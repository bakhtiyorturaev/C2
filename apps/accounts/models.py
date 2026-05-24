from django.conf import settings
from django.contrib.auth.models import AbstractUser
from django.db import models

from core.models import AuditModel
from core.constants import UserRole, StudentStatus, WarningLevel


# ======================================================
# User Model

class User(AbstractUser, AuditModel):
    first_name = models.CharField(max_length=255, blank=True, null=True)
    last_name = models.CharField(max_length=255, blank=True, null=True)
    middle_name = models.CharField(max_length=255, blank=True, null=True)

    role = models.CharField(
        max_length=20,
        choices=UserRole.choices,
        default=UserRole.STUDENT,
    )

    phone = models.CharField(max_length=20, blank=True, null=True)
    is_verified = models.BooleanField(default=False)

    class Meta:
        verbose_name = "Foydalanuvchi"
        verbose_name_plural = "Foydalanuvchilar"
        db_table = "users"
        indexes = [
            models.Index(fields=["role"]),
            models.Index(fields=["username"]),
        ]

    def __str__(self):
        full_name = self.get_full_name()
        if full_name:
            return f"{full_name} ({self.role})"
        return self.username

    @property
    def is_admin(self):
        return self.role == "admin"

    @property
    def is_student(self):
        return self.role == "student"

    @property
    def is_teacher(self):
        return self.role == "teacher"

# ======================================================
# Student Profile

class StudentProfile(AuditModel):
    user = models.OneToOneField(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        related_name="student_profile"
    )

    group = models.ForeignKey(
        "academics.Group",
        on_delete=models.SET_NULL,
        null=True,
        related_name="students"
    )
    faculty = models.ForeignKey(
        "academics.Faculty",
        on_delete=models.SET_NULL,
        null=True,
        related_name="students"
    )
    major = models.ForeignKey("academics.Major", on_delete=models.SET_NULL, null=True)

    course = models.PositiveIntegerField(default=1)
    student_id = models.CharField(max_length=20, unique=True, null=True, blank=True)
    gpa = models.FloatField(default=0.0)

    status = models.CharField(
        max_length=20,
        choices=StudentStatus.choices,
        default=StudentStatus.ACTIVE,
    )

    class Meta:
        verbose_name = "Talaba"
        verbose_name_plural = "Talabalar"
        db_table = "student_profiles"
        indexes = [
            models.Index(fields=["status"]),
        ]

    def __str__(self):
        return f"{self.user.get_full_name()} - {self.student_id}"


# ======================================================
# Teacher Profile
class TeacherProfile(AuditModel):
    class Position(models.TextChoices):
        ASSISTANT      = "assistant",     "Assistant"
        SENIOR_TEACHER = "senior_teacher", "Senior Teacher"
        DOCENT         = "docent",         "Docent"
        PROFESSOR      = "professor",      "Professor"

    class TeacherStatus(models.TextChoices):
        ACTIVE   = "active",   "Active"
        ON_LEAVE = "on_leave", "On Leave"
        PASSIVE  = "passive",  "Passive"

    user = models.OneToOneField(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        related_name="teacher_profile"
    )
    cafedra = models.ForeignKey(
        "academics.Cafedra",
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="teachers"
    )

    position = models.CharField(
        max_length=50,
        choices=Position.choices,
        default=Position.ASSISTANT,
    )
    experience_years = models.PositiveIntegerField(default=0)
    status = models.CharField(
        max_length=20,
        choices=TeacherStatus.choices,
        default=TeacherStatus.ACTIVE,
    )

    class Meta:
        verbose_name = "O'qituvchi"
        verbose_name_plural = "O'qituvchilar"
        db_table = "teacher_profiles"

    def __str__(self):
        return f"{self.user.get_full_name()} - Teacher"
