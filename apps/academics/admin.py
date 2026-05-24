from django.contrib import admin

from config.settings import ADMIN_PER_PAGE
from .models import (
    Group,
    Subject,
    Grade,
    Faculty,
    AcademicYear,
    Semester,
    Timetable,
    Curriculum,
    Major,
    Cafedra,
    LessonCancellation,
)



@admin.register(Group)
class GroupAdmin(admin.ModelAdmin):
    list_display = ("name", "cr_on")
    search_fields = ("name",)
    list_filter = ()
    ordering = ("name",)
    list_per_page = ADMIN_PER_PAGE


@admin.register(Subject)
class SubjectAdmin(admin.ModelAdmin):
    list_display = ("name", "get_groups", "get_teachers", "credits")
    search_fields = ("name", "group__name", "teachers__username")
    list_filter = ("group", "teachers")
    ordering = ("group", "name")
    list_per_page = ADMIN_PER_PAGE


    def get_groups(self, obj):
        return ", ".join([g.name for g in obj.group.all()])

    get_groups.short_description = "Groups"

    def get_teachers(self, obj):
        return ", ".join([t.user.get_full_name() for t in obj.teachers.all()])

    get_teachers.short_description = "Teachers"

    def get_queryset(self, request):
        queryset = super().get_queryset(request)
        return queryset.prefetch_related("group", "teachers")


@admin.register(Grade)
class GradeAdmin(admin.ModelAdmin):
    list_display = ("student", "subject", "score", "semester", "cr_on")
    search_fields = (
        "student__user__username",
        "subject__name",
    )
    list_filter = ("semester", "subject__group")
    ordering = ("-cr_on",)
    list_per_page = ADMIN_PER_PAGE


    def get_queryset(self, request):
        queryset = super().get_queryset(request)
        return queryset.select_related("student__user", "subject")

from django.contrib import admin
from .models import Attendance


@admin.register(Attendance)
class AttendanceAdmin(admin.ModelAdmin):

    list_display = (
        "student",
        "subject",
        "date",
        "status",
        "absence_kind",
        "cr_on",
    )

    list_filter = (
        "status",
        "absence_kind",
        "date",
        "subject",
    )

    search_fields = (
        "student__user__first_name",
        "student__user__last_name",
        "subject__name",
    )

    date_hierarchy = "date"

    ordering = ("-date",)

    autocomplete_fields = ("student", "subject")
    list_per_page = ADMIN_PER_PAGE


@admin.register(Faculty)
class FacultyAdmin(admin.ModelAdmin):
    list_display = ("name", "code")
    search_fields = ("name", "code")
    list_per_page = ADMIN_PER_PAGE



@admin.register(AcademicYear)
class AcademicYearAdmin(admin.ModelAdmin):
    list_display = ("name", "is_current")
    list_per_page = ADMIN_PER_PAGE



@admin.register(Semester)
class SemesterAdmin(admin.ModelAdmin):
    list_display = ("academic_year", "number", "is_current")
    list_filter = ("academic_year",)
    search_fields = ("academic_year__name", "number")
    list_per_page = ADMIN_PER_PAGE



@admin.register(Timetable)
class TimetableAdmin(admin.ModelAdmin):
    list_display = ("group", "subject", "weekday", "pair", "teacher", "room")
    list_filter = ("weekday", "pair", "semester", "group")
    search_fields = ("group__name", "subject__name", "teacher__user__last_name")
    list_per_page = ADMIN_PER_PAGE


@admin.register(LessonCancellation)
class LessonCancellationAdmin(admin.ModelAdmin):
    list_display = ("timetable", "date", "reason")
    list_filter = ("date", "timetable__group")
    search_fields = ("timetable__group__name", "timetable__subject__name", "reason")
    list_per_page = ADMIN_PER_PAGE

@admin.register(Curriculum)
class CurriculumAdmin(admin.ModelAdmin):
    list_display = (
        "major",
        "subject",
        "semester",
        "lecture_hours",
        "practice_hours",
        "laboratory_hours",
        "get_total_hours",
    )
    list_filter = ("major__faculty", "major", "semester__academic_year", "semester")
    search_fields = ("major__name", "major__code", "subject__name", "semester__academic_year__name")
    autocomplete_fields = ("major", "subject", "semester")
    list_select_related = ("major__faculty", "subject", "semester__academic_year")
    ordering = ("major__name", "semester__academic_year__name", "semester__number", "subject__name")
    list_per_page = ADMIN_PER_PAGE

    fieldsets = (
        ("Asosiy ma'lumotlar", {
            "fields": ("major", "subject", "semester"),
        }),
        ("Dars soatlari", {
            "fields": ("lecture_hours", "practice_hours", "laboratory_hours"),
            "description": "Jadvaldagi darslar shu yerda kiritilgan jami soat tugaguncha ko'rsatiladi. Har 1 para = 2 soat.",
        }),
    )

    def get_total_hours(self, obj):
        return obj.lecture_hours + obj.practice_hours + obj.laboratory_hours

    get_total_hours.short_description = "Jami soat"

@admin.register(Major)
class MajorAdmin(admin.ModelAdmin):
    list_display = ("name", "code", "faculty")
    list_filter = ("faculty",)
    search_fields = ("name", "code")
    list_per_page = ADMIN_PER_PAGE

@admin.register(Cafedra)
class CafedraAdmin(admin.ModelAdmin):
    list_display = ("name", "faculty")
    list_filter = ("faculty",)
    search_fields = ("name", "faculty__name")
    list_per_page = ADMIN_PER_PAGE
