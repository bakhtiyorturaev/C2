from core.models import AuditModel
from django.db import models
from django.utils import timezone
from core.constants import Weekday, LessonPair
from core.constants import AttendanceAbsenceKind

# ======================================================
# BASIC STRUCTURE

class Faculty(AuditModel):
    name = models.CharField(max_length=255)
    code = models.CharField(max_length=50, unique=True)

    class Meta:
        verbose_name = "Fakultet"
        verbose_name_plural = "Fakultetlar"
        db_table = "faculties"

    def __str__(self):
        return self.name


class Major(AuditModel):
    name = models.CharField(max_length=150)
    code = models.CharField(max_length=20, unique=True)
    faculty = models.ForeignKey(
        Faculty,
        on_delete=models.CASCADE,
        related_name="majors",
        null=True,
        blank=True
    )

    class Meta:
        verbose_name = "Ta'lim yo'nalishi"
        verbose_name_plural = "Ta'lim yo'nalishlari"
        db_table = "majors"
        ordering = ["name"]
        indexes = [
            models.Index(fields=["code"]),
        ]

    def __str__(self):
        return f"{self.code} - {self.name}"


class Cafedra(AuditModel):
    name = models.CharField(max_length=100)
    faculty = models.ForeignKey(
        Faculty,
        on_delete=models.CASCADE,
        related_name="cafedras",
        null=True,
        blank=True
    )

    class Meta:
        verbose_name = "Kafedra"
        verbose_name_plural = "Kafedralar"
        db_table = "cafedras"

    def __str__(self):
        return self.name


class Group(AuditModel):
    name = models.CharField(max_length=100, unique=True)
    major = models.ForeignKey(
        Major,
        on_delete=models.CASCADE,
        related_name="groups",
        null=True,
        blank=True
    )

    class Meta:
        verbose_name = "Guruh"
        verbose_name_plural = "Guruhlar"
        db_table = "t_groups"
        ordering = ["name"]

    def __str__(self):
        return self.name


# ======================================================
# ACADEMIC CALENDAR

class AcademicYear(AuditModel):
    name = models.CharField(max_length=20) # e.g. "2023-2024"
    is_current = models.BooleanField(default=False)

    class Meta:
        verbose_name = "Akademik kalendar"
        verbose_name_plural = "Akademik kalendarlar"
        db_table = "academic_years"

    def __str__(self):
        return self.name


class Semester(AuditModel):
    academic_year = models.ForeignKey(
        AcademicYear,
        on_delete=models.CASCADE,
        related_name="semesters"
    )
    number = models.IntegerField()  # 1-8
    is_current = models.BooleanField(default=False)

    class Meta:
        verbose_name = "Semestr"
        verbose_name_plural = "Semestrlar"
        db_table = "semesters"
        unique_together = ("academic_year", "number")

    def __str__(self):
        return f"{self.academic_year.name} - {self.number}-semestr"


# ======================================================
# SUBJECTS & CURRICULUM

class Subject(AuditModel):
    name = models.CharField(max_length=100)
    group = models.ManyToManyField(
        Group,
        related_name="subjects",
        blank = True
    )

    teachers = models.ManyToManyField(
        "accounts.TeacherProfile",
        blank=True,
        related_name="subjects"
    )

    credits = models.IntegerField(default=3)

    class Meta:
        verbose_name = "Fanlar"
        verbose_name_plural = "Fanlar"
        db_table = "subjects"

    def __str__(self):
        return self.name


class Curriculum(AuditModel): #O'quv rejasi
    major = models.ForeignKey(
        Major,
        on_delete=models.CASCADE,
        related_name="curriculums"
    )
    subject = models.ForeignKey(
        Subject,
        on_delete=models.CASCADE,
        related_name="curriculums"
    )
    semester = models.ForeignKey(
        Semester,
        on_delete=models.CASCADE,
        related_name="curriculums"
    )
    
    lecture_hours    = models.PositiveIntegerField(default=0)
    practice_hours   = models.PositiveIntegerField(default=0)
    laboratory_hours = models.PositiveIntegerField(default=0)

    class Meta:
        verbose_name = "Fan soati"
        verbose_name_plural = "Fan soatlari"
        db_table = "curriculums"
        unique_together = ("major", "subject", "semester")

    def __str__(self):
        return f"{self.major.name} - {self.subject.name} ({self.semester.number}-semestr)"


# ======================================================
# EDUCATIONAL PROCESS

class Timetable(AuditModel):
    group = models.ForeignKey(
        Group,
        on_delete=models.CASCADE,
        related_name="schedules"
    )
    subject = models.ForeignKey(
        Subject,
        on_delete=models.CASCADE,
        related_name="schedules"
    )
    teacher = models.ForeignKey(
        "accounts.TeacherProfile",
        on_delete=models.CASCADE,
        related_name="schedules"
    )
    semester = models.ForeignKey(
        Semester,
        on_delete=models.CASCADE,
        related_name="schedules"
    )

    weekday = models.CharField(max_length=1, choices=Weekday.choices)
    pair    = models.CharField(max_length=1, choices=LessonPair.choices)
    room    = models.CharField(max_length=50, blank=True, null=True)

    class Meta:
        verbose_name = "Dars jadval"
        verbose_name_plural = "Dars jadval"
        db_table = "timetables"
        unique_together = ("group", "semester", "weekday", "pair")

    def __str__(self):
        return f"{self.group.name} - {self.subject.name} ({self.get_weekday_display()})"


class LessonCancellation(AuditModel):
    timetable = models.ForeignKey(
        Timetable,
        on_delete=models.CASCADE,
        related_name="cancellations"
    )
    date = models.DateField()
    reason = models.CharField(max_length=255, blank=True, null=True)

    class Meta:
        verbose_name = "Darsnii bekor qilish"
        verbose_name_plural = "Darslarni bekor qilish"
        db_table = "lesson_cancellations"
        unique_together = ("timetable", "date")
        ordering = ["date", "timetable__group__name"]
        indexes = [
            models.Index(fields=["date"]),
        ]

    def __str__(self):
        return f"{self.timetable} - bekor ({self.date})"


class Grade(AuditModel):
    student = models.ForeignKey(
        "accounts.StudentProfile",
        on_delete=models.CASCADE,
        related_name="grades"
    )

    subject = models.ForeignKey(
        Subject,
        on_delete=models.CASCADE,
        related_name="grades"
    )

    score = models.FloatField()
    semester = models.ForeignKey(
        Semester,
        on_delete=models.CASCADE,
        related_name="grades",
        null=True
    )

    class Meta:
        verbose_name = "Baho"
        verbose_name_plural = "Baholar"
        db_table = "grades"
        indexes = [
            models.Index(fields=["semester"]),
        ]

    def __str__(self):
        return f"{self.student} - {self.subject} - {self.score}"


ATTENDANCE_STATUS = [
    ("present", "Bor"),
    ("absent", "Yo'q"),
]

class Attendance(AuditModel):
    student = models.ForeignKey(
        "accounts.StudentProfile",
        on_delete=models.CASCADE,
        related_name="attendances"
    )
    subject = models.ForeignKey(
        Subject,
        on_delete=models.CASCADE,
        related_name="attendances"
    )
    timetable = models.ForeignKey(
        Timetable,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="attendances"
    )
    date = models.DateField(default=timezone.now)
    status = models.CharField(
        max_length=10,
        choices=ATTENDANCE_STATUS
    )
    absence_kind = models.CharField(
        max_length=20,
        choices=AttendanceAbsenceKind.choices,
        blank=True,
        default="",
    )

    class Meta:
        verbose_name = "Davomat"
        verbose_name_plural = "Davomat"
        db_table = "attendance"
        unique_together = ("student", "timetable", "date")
        indexes = [
            models.Index(fields=["status"]),
        ]

    def __str__(self):
        return f"{self.student} - {self.date} - {self.status}"
