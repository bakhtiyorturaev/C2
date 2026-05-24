from django.urls import path
from .views import (
    group_list, subject_list, grade_create, 
    attendance_list, attendance_create, attendance_report, attendance_journal_detail, timetable_attendance_mark,
    timetable_list, timetable_create, timetable_update, timetable_delete, timetable_autocomplete,
    lesson_cancellation_create, lesson_cancellation_delete,
)

urlpatterns = [
    path("groups/", group_list, name="group_list"),
    path("subjects/", subject_list, name="subject_list"),
    path("grades/create/", grade_create, name="grade_create"),

    path("attendance/", attendance_list, name="attendance_list"),
    path("attendance/<int:pk>/", attendance_journal_detail, name="attendance_journal_detail"),
    path("attendance/create/", attendance_create, name="attendance_create"),
    path("attendance/report/", attendance_report, name="attendance_report"),
    path("timetable/<int:pk>/attendance/", timetable_attendance_mark, name="timetable_attendance_mark"),

    path("timetable/", timetable_list, name="timetable_list"),
    path("timetable/create/", timetable_create, name="timetable_create"),
    path("timetable/<int:pk>/edit/", timetable_update, name="timetable_update"),
    path("timetable/<int:pk>/delete/", timetable_delete, name="timetable_delete"),
    path("timetable/<int:pk>/cancel/", lesson_cancellation_create, name="lesson_cancellation_create"),
    path("lesson-cancellations/<int:pk>/delete/", lesson_cancellation_delete, name="lesson_cancellation_delete"),
    path("timetable/autocomplete/<str:field_name>/", timetable_autocomplete, name="timetable_autocomplete"),
]
