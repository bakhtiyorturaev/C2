from django.shortcuts import render, redirect, get_object_or_404
from django.contrib.auth.decorators import login_required
from django.core.paginator import Paginator
from django.db.models import Q, Count
from django.conf import settings
from django.utils import timezone
from django.contrib import messages
from django.core.exceptions import PermissionDenied
from django.utils.http import url_has_allowed_host_and_scheme
from django.http import JsonResponse
from django.urls import reverse
from datetime import date, timedelta
from collections import defaultdict
import calendar

from core.constants import (
    PAIR_TIME_MAP,
    Weekday,
    LessonPair,
    AttendanceAbsenceKind,
    get_pair_end_time,
    get_pair_time_label,
    get_lesson_pairs,
)
from .models import (
    AcademicYear,
    Curriculum,
    Group,
    Subject,
    Grade,
    Attendance,
    Timetable,
    Semester,
    LessonCancellation,
)
from apps.accounts.models import TeacherProfile
from .forms import (
    GradeForm,
    AttendanceForm,
    TimetableForm,
    LessonCancellationForm,
)
from .services import calculate_gpa

MONTH_LABELS = [
    "Yanvar",
    "Fevral",
    "Mart",
    "Aprel",
    "May",
    "Iyun",
    "Iyul",
    "Avgust",
    "Sentabr",
    "Oktabr",
    "Noyabr",
    "Dekabr",
]


def _get_curriculum_hours_lookup(schedules):
    schedule_list = list(schedules)
    major_ids = {item.group.major_id for item in schedule_list if getattr(item.group, "major_id", None)}
    subject_ids = {item.subject_id for item in schedule_list}
    semester_ids = {item.semester_id for item in schedule_list}

    lookup = {}
    if major_ids and subject_ids and semester_ids:
        curricula = Curriculum.objects.filter(
            major_id__in=major_ids,
            subject_id__in=subject_ids,
            semester_id__in=semester_ids,
        )
        for curriculum in curricula:
            lookup[(curriculum.major_id, curriculum.subject_id, curriculum.semester_id)] = (
                curriculum.lecture_hours + curriculum.practice_hours + curriculum.laboratory_hours
            )

    for item in schedule_list:
        key = (item.group.major_id, item.subject_id, item.semester_id)
        lookup.setdefault(key, max(item.subject.credits * 30, 0))

    return lookup


def _get_semester_date_range(semester):
    today = timezone.localdate()
    fallback_start = date(today.year, today.month, 1)
    fallback_end = fallback_start + timedelta(days=180)

    if not semester or not semester.academic_year_id or not semester.academic_year.name:
        return fallback_start, fallback_end

    parts = str(semester.academic_year.name).split("-")
    try:
        start_year = int(parts[0])
        end_year = int(parts[1]) if len(parts) > 1 else start_year + 1
    except (TypeError, ValueError):
        return fallback_start, fallback_end

    if semester.number % 2 == 1:
        # Toq semestrlar: sentabrdan dekabr oxirigacha
        return date(start_year, 9, 1), date(start_year, 12, 31)
    # Juft semestrlar: yanvardan may oxirigacha
    return date(end_year, 1, 1), date(end_year, 5, 31)


def _build_active_occurrence_map(schedules, visible_start, visible_end):
    schedule_list = list(schedules)
    active_dates_by_schedule = defaultdict(set)
    if not schedule_list:
        return active_dates_by_schedule

    curriculum_hours_lookup = _get_curriculum_hours_lookup(schedule_list)
    grouped_schedules = defaultdict(list)
    for item in schedule_list:
        grouped_schedules[(item.group_id, item.subject_id, item.semester_id)].append(item)

    for grouped_items in grouped_schedules.values():
        sample = grouped_items[0]
        semester_start, semester_end = _get_semester_date_range(sample.semester)
        search_end = min(semester_end, visible_end)
        if semester_start > search_end:
            continue

        total_hours = curriculum_hours_lookup.get(
            (sample.group.major_id, sample.subject_id, sample.semester_id),
            max(sample.subject.credits * 30, 0),
        )
        max_sessions = total_hours // 2
        if total_hours % 2:
            max_sessions += 1
        if max_sessions <= 0:
            continue

        candidates = []
        for lesson in grouped_items:
            first_date = semester_start + timedelta(days=(int(lesson.weekday) - semester_start.isoweekday()) % 7)
            current_date = first_date
            while current_date <= search_end:
                candidates.append((current_date, lesson.pair, lesson.pk))
                current_date += timedelta(days=7)

        candidates.sort(key=lambda item: (item[0], item[1], item[2]))
        for current_date, _, schedule_id in candidates[:max_sessions]:
            if visible_start <= current_date <= visible_end:
                active_dates_by_schedule[schedule_id].add(current_date)

    return active_dates_by_schedule


def _get_safe_next_url(request, fallback_name="timetable_list"):
    next_url = request.POST.get("next") or request.GET.get("next")
    allowed_hosts = {"testserver", "localhost", "127.0.0.1"}
    allowed_hosts.update(host for host in settings.ALLOWED_HOSTS if host != "*")
    if next_url and url_has_allowed_host_and_scheme(
        url=next_url,
        allowed_hosts=allowed_hosts,
        require_https=request.is_secure(),
    ):
        return next_url
    return redirect(fallback_name).url


def _ensure_admin(request):
    if request.user.role != "admin":
        raise PermissionDenied


def _build_week_days(base_date):
    from core.constants import Weekday

    weekday_meta = [
        (Weekday.MONDAY, "Dushanba"),
        (Weekday.TUESDAY, "Seshanba"),
        (Weekday.WEDNESDAY, "Chorshanba"),
        (Weekday.THURSDAY, "Payshanba"),
        (Weekday.FRIDAY, "Juma"),
        (Weekday.SATURDAY, "Shanba"),
        (Weekday.SUNDAY, "Yakshanba"),
    ]
    week_start = base_date - timedelta(days=base_date.weekday())
    days = []
    for index, (value, label) in enumerate(weekday_meta):
        current_date = week_start + timedelta(days=index)
        days.append(
            {
                "val": value,
                "label": label,
                "date": f"{current_date.day} / {current_date.month} / {current_date.year}",
                "iso_date": current_date.isoformat(),
                "actual_date": current_date,
                "is_today": current_date == base_date,
                "is_weekend": value in {Weekday.SATURDAY, Weekday.SUNDAY},
            }
        )
    return week_start, days


def _build_admin_week_context(base_queryset, days, selected_group_id="", selected_day="", search_query=""):
    day_by_weekday = {day["val"]: day["actual_date"] for day in days}
    week_dates = [day["actual_date"] for day in days]

    recurring_queryset = base_queryset
    if selected_group_id:
        recurring_queryset = recurring_queryset.filter(group_id=selected_group_id)
    if selected_day:
        recurring_queryset = recurring_queryset.filter(weekday=selected_day)
    if search_query:
        recurring_queryset = recurring_queryset.filter(
            Q(subject__name__icontains=search_query)
            | Q(teacher__user__first_name__icontains=search_query)
            | Q(teacher__user__last_name__icontains=search_query)
            | Q(group__name__icontains=search_query)
            | Q(room__icontains=search_query)
        )

    recurring_weekday_values = [day["val"] for day in days]
    recurring_queryset = recurring_queryset.filter(weekday__in=recurring_weekday_values)
    active_occurrence_map = _build_active_occurrence_map(
        recurring_queryset,
        visible_start=min(week_dates),
        visible_end=max(week_dates),
    )

    cancellation_filters = Q(date__in=week_dates)
    if selected_group_id:
        cancellation_filters &= Q(timetable__group_id=selected_group_id)
    if selected_day:
        cancellation_filters &= Q(timetable__weekday=selected_day)
    if search_query:
        cancellation_filters &= (
            Q(timetable__subject__name__icontains=search_query)
            | Q(timetable__teacher__user__first_name__icontains=search_query)
            | Q(timetable__teacher__user__last_name__icontains=search_query)
            | Q(timetable__group__name__icontains=search_query)
            | Q(timetable__room__icontains=search_query)
        )

    cancellations = {
        (item.timetable_id, item.date): item
        for item in LessonCancellation.objects.select_related("timetable__group", "timetable__subject").filter(cancellation_filters)
    }

    grid = {day["val"]: {} for day in days}
    list_rows = []

    for item in recurring_queryset:
        actual_date = day_by_weekday.get(item.weekday)
        if not actual_date:
            continue
        if actual_date not in active_occurrence_map.get(item.pk, set()):
            continue
        cancellation = cancellations.get((item.pk, actual_date))
        if cancellation:
            list_rows.append(
                {
                    "id": item.pk,
                    "type": "cancelled",
                    "date": actual_date,
                    "group_name": item.group.name,
                    "subject_name": item.subject.name,
                    "teacher_name": item.teacher.user.get_full_name() or item.teacher.user.username,
                    "room": item.room or "—",
                    "pair": item.pair,
                    "source": item,
                    "reason": cancellation.reason or "",
                    "cancel_id": cancellation.pk,
                }
            )
            continue

        card = {
            "id": item.pk,
            "type": "recurring",
            "title": item.subject.name,
            "teacher_name": item.teacher.user.get_full_name() or item.teacher.user.username,
            "room": item.room or "Auditoriya belgilanmagan",
            "pair": item.pair,
            "date": actual_date,
            "edit_url": f"/academics/timetable/{item.pk}/edit/",
            "delete_url": f"/academics/timetable/{item.pk}/delete/",
            "cancel_url": f"/academics/timetable/{item.pk}/cancel/?date={actual_date.isoformat()}",
        }
        grid[item.weekday].setdefault(item.pair, []).append(card)
        list_rows.append(
            {
                "id": item.pk,
                "type": "recurring",
                "date": actual_date,
                "group_name": item.group.name,
                "subject_name": item.subject.name,
                "teacher_name": item.teacher.user.get_full_name() or item.teacher.user.username,
                "room": item.room or "—",
                "pair": item.pair,
                "source": item,
            }
        )

    list_rows.sort(key=lambda row: (row["date"], row["pair"], row["group_name"], row["subject_name"]))
    return grid, list_rows, cancellations


def _parse_month_start(raw_value):
    today = timezone.localdate()
    if raw_value:
        try:
            year_str, month_str = raw_value.split("-", 1)
            year = int(year_str)
            month = int(month_str)
            return date(year, month, 1)
        except (TypeError, ValueError):
            pass
    return date(today.year, today.month, 1)


def _shift_month(month_start, offset):
    year = month_start.year
    month = month_start.month + offset

    while month < 1:
        month += 12
        year -= 1
    while month > 12:
        month -= 12
        year += 1

    return date(year, month, 1)


def _build_teacher_month_context(teacher, selected_semester_id="", selected_month=""):
    from core.constants import Weekday

    weekday_columns = [
        {"value": Weekday.MONDAY, "label": "Dushanba"},
        {"value": Weekday.TUESDAY, "label": "Seshanba"},
        {"value": Weekday.WEDNESDAY, "label": "Chorshanba"},
        {"value": Weekday.THURSDAY, "label": "Payshanba"},
        {"value": Weekday.FRIDAY, "label": "Juma"},
        {"value": Weekday.SATURDAY, "label": "Shanba"},
    ]

    semester_options = Semester.objects.filter(schedules__teacher=teacher).select_related("academic_year").distinct().order_by(
        "-academic_year__name", "number"
    )
    selected_semester = None
    if selected_semester_id:
        selected_semester = semester_options.filter(pk=selected_semester_id).first()
    if selected_semester is None:
        selected_semester = semester_options.filter(is_current=True).first() or semester_options.first()

    schedules = Timetable.objects.filter(teacher=teacher).select_related("group", "subject", "teacher__user", "semester")
    if selected_semester:
        schedules = schedules.filter(semester=selected_semester)
    semester_start, semester_end = _get_semester_date_range(selected_semester)
    if selected_month:
        month_start = _parse_month_start(selected_month)
    else:
        today = timezone.localdate()
        if semester_start <= today <= semester_end:
            month_start = date(today.year, today.month, 1)
        else:
            # Agar hozirgi oy semestr doirasida bo'lmasa, semestr boshiga o'tamiz
            month_start = date(semester_start.year, semester_start.month, 1)

    def build_visible_map(target_month_start):
        target_month_end = date(
            target_month_start.year,
            target_month_start.month,
            calendar.monthrange(target_month_start.year, target_month_start.month)[1],
        )
        active_map = _build_active_occurrence_map(
            schedules,
            visible_start=target_month_start,
            visible_end=target_month_end,
        )
        return target_month_end, active_map

    month_end, active_occurrence_map = build_visible_map(month_start)
    if not selected_month and not any(active_occurrence_map.values()):
        fallback_month_start = date(semester_start.year, semester_start.month, 1)
        month_start = fallback_month_start
        month_end, active_occurrence_map = build_visible_map(month_start)

    weekday_lookup = defaultdict(list)
    visible_weekdays = {column["value"] for column in weekday_columns}
    for item in schedules:
        if item.weekday in visible_weekdays:
            weekday_lookup[item.weekday].append(item)

    for items in weekday_lookup.values():
        items.sort(key=lambda lesson: (lesson.pair, lesson.group.name, lesson.subject.name))

    cancellations = {
        (cancellation.timetable_id, cancellation.date)
        for cancellation in LessonCancellation.objects.filter(
            timetable__in=schedules,
            date__gte=month_start,
            date__lte=month_end,
        )
    }

    month_grid = []
    month_calendar = calendar.Calendar(firstweekday=0)
    today = timezone.localdate()

    for week in month_calendar.monthdatescalendar(month_start.year, month_start.month):
        week_cells = []
        for current_date in week[:6]:
            weekday_value = str(current_date.isoweekday())
            day_items = []
            for lesson in weekday_lookup.get(weekday_value, []):
                if current_date not in active_occurrence_map.get(lesson.pk, set()):
                    continue
                if (lesson.pk, current_date) in cancellations:
                    continue
                day_items.append(
                    {
                        "subject_name": lesson.subject.name,
                        "group_name": lesson.group.name,
                        "room": lesson.room or "Xona belgilanmagan",
                        "pair_label": lesson.get_pair_display(),
                        "time_label": PAIR_TIME_MAP.get(lesson.pair, ""),
                        "attendance_url": f"{reverse('timetable_attendance_mark', args=[lesson.pk])}?date={current_date.isoformat()}",
                    }
                )

            week_cells.append(
                {
                    "date": current_date,
                    "day_number": current_date.day,
                    "is_current_month": current_date.month == month_start.month,
                    "is_today": current_date == today,
                    "items": day_items,
                }
            )
        month_grid.append(week_cells)

    prev_month = _shift_month(month_start, -1)
    next_month = _shift_month(month_start, 1)

    return {
        "teacher_schedule": schedules.order_by("weekday", "pair", "group__name", "subject__name"),
        "weekday_columns": weekday_columns,
        "month_grid": month_grid,
        "month_label": f"{MONTH_LABELS[month_start.month - 1]} {month_start.year}",
        "current_month": month_start.strftime("%Y-%m"),
        "prev_month": prev_month.strftime("%Y-%m"),
        "next_month": next_month.strftime("%Y-%m"),
        "semester_options": semester_options,
        "selected_semester": selected_semester,
        "selected_semester_id": str(selected_semester.pk) if selected_semester else "",
        "total_lessons": schedules.count(),
    }


def _build_student_week_context(student, selected_semester_id="", selected_week=""):
    if not student or not student.group_id:
        return {
            "semester_options": Semester.objects.none(),
            "selected_semester_id": "",
            "selected_semester": None,
            "week_days": [],
            "pair_rows": [],
            "week_label": "",
            "prev_week": "",
            "next_week": "",
            "today_week": timezone.localdate().isoformat(),
            "has_lessons": False,
            "student_group_label": "Guruh yo'q",
        }

    group = student.group
    schedules = (
        Timetable.objects.filter(group=group)
        .select_related("group", "subject", "teacher__user", "semester__academic_year")
        .order_by("weekday", "pair")
    )
    semester_options = (
        Semester.objects.filter(schedules__group=group)
        .select_related("academic_year")
        .distinct()
        .order_by("-academic_year__name", "number")
    )
    selected_semester = None
    if selected_semester_id:
        selected_semester = semester_options.filter(pk=selected_semester_id).first()
    if selected_semester is None:
        selected_semester = semester_options.filter(is_current=True).first() or semester_options.first()
    if selected_semester:
        schedules = schedules.filter(semester=selected_semester)

    semester_start, semester_end = _get_semester_date_range(selected_semester)

    try:
        if selected_week:
            base_date = date.fromisoformat(selected_week)
        else:
            today = timezone.localdate()
            if selected_semester and not (semester_start <= today <= semester_end):
                # Agar bugun tanlangan semestrga kirmasa, semestr boshini ko'rsatamiz
                base_date = semester_start
            else:
                base_date = today
    except ValueError:
        base_date = timezone.localdate()

    week_start, days = _build_week_days(base_date)
    visible_days = [day for day in days if day["val"] != Weekday.SUNDAY]
    visible_dates = [day["actual_date"] for day in visible_days]
    visible_start = min(visible_dates) if visible_dates else week_start
    visible_end = max(visible_dates) if visible_dates else week_start

    active_occurrence_map = _build_active_occurrence_map(
        schedules,
        visible_start=visible_start,
        visible_end=visible_end,
    )
    cancellations = {
        (item.timetable_id, item.date)
        for item in LessonCancellation.objects.filter(
            timetable__group=group,
            date__gte=visible_start,
            date__lte=visible_end,
        )
    }

    day_by_weekday = {day["val"]: day for day in visible_days}
    grid = {day["val"]: {} for day in visible_days}
    has_lessons = False
    for item in schedules:
        target_day = day_by_weekday.get(item.weekday)
        if not target_day:
            continue
        current_date = target_day["actual_date"]
        if current_date not in active_occurrence_map.get(item.pk, set()):
            continue
        if (item.pk, current_date) in cancellations:
            continue
        grid[item.weekday][item.pair] = {
            "subject_name": item.subject.name,
            "teacher_name": item.teacher.user.get_full_name() or item.teacher.user.username,
            "room": item.room or "Xona belgilanmagan",
            "lesson_kind": _get_lesson_kind_label(item),
            "time_label": get_pair_time_label(item.pair, compact=False),
            "is_today": current_date == timezone.localdate(),
        }
        has_lessons = True

    pair_rows = []
    for pair_meta in get_lesson_pairs():
        pair_value = pair_meta["val"]
        pair_rows.append(
            {
                "pair": pair_value,
                "pair_label": f"{pair_meta['number']}-juftlik",
                "time_label": get_pair_time_label(pair_value, compact=False),
                "cells": [grid[day["val"]].get(pair_value) for day in visible_days],
            }
        )

    week_label = (
        f"{visible_days[0]['actual_date'].day} {MONTH_LABELS[visible_days[0]['actual_date'].month - 1][:3].lower()} - "
        f"{visible_days[-1]['actual_date'].day} {MONTH_LABELS[visible_days[-1]['actual_date'].month - 1][:3].lower()}"
        if visible_days else ""
    )

    return {
        "semester_options": semester_options,
        "selected_semester_id": str(selected_semester.pk) if selected_semester else "",
        "selected_semester": selected_semester,
        "week_days": visible_days,
        "pair_rows": pair_rows,
        "week_label": week_label,
        "prev_week": (week_start - timedelta(days=7)).isoformat(),
        "next_week": (week_start + timedelta(days=7)).isoformat(),
        "today_week": timezone.localdate().isoformat(),
        "has_lessons": has_lessons,
        "student_group_label": group.name,
    }


def _is_teacher_attendance_locked(lesson, target_date):
    today = timezone.localdate()
    if target_date != today:
        return True

    lesson_end_time = get_pair_end_time(lesson.pair)
    if lesson_end_time is None:
        return False

    return timezone.localtime().time() > lesson_end_time


def _get_lesson_kind_label(lesson):
    if lesson.pair in {"2", "4", "6"}:
        return "Amaliy"
    return "Ma'ruza"


def _get_timetable_component_total_hours(timetable):
    if not timetable.group.major_id or not timetable.semester_id:
        return max(timetable.subject.credits * 30, 0)

    curriculum = Curriculum.objects.filter(
        major_id=timetable.group.major_id,
        subject=timetable.subject,
        semester=timetable.semester,
    ).first()
    if not curriculum:
        return max(timetable.subject.credits * 30, 0)

    lesson_kind = _get_lesson_kind_label(timetable)
    if lesson_kind == "Amaliy":
        component_hours = curriculum.practice_hours
    elif lesson_kind == "Laboratoriya":
        component_hours = curriculum.laboratory_hours
    else:
        component_hours = curriculum.lecture_hours

    return component_hours or (curriculum.lecture_hours + curriculum.practice_hours + curriculum.laboratory_hours) or max(
        timetable.subject.credits * 30, 0
    )


def _get_teacher_journal_queryset(teacher):
    if not teacher:
        return Timetable.objects.none()

    return (
        Timetable.objects.filter(teacher=teacher)
        .select_related("group", "subject", "teacher__user", "semester__academic_year")
        .order_by("-semester__academic_year__name", "semester__number", "group__name", "subject__name", "pair")
    )


def _get_timetable_session_dates(timetable, up_to_date=None):
    if up_to_date is None:
        up_to_date = timezone.localdate()

    semester_start, semester_end = _get_semester_date_range(timetable.semester)
    visible_end = min(up_to_date, semester_end)
    if semester_start > visible_end:
        return []

    active_map = _build_active_occurrence_map(
        [timetable],
        visible_start=semester_start,
        visible_end=visible_end,
    )
    cancelled_dates = set(
        LessonCancellation.objects.filter(
            timetable=timetable,
            date__gte=semester_start,
            date__lte=visible_end,
        ).values_list("date", flat=True)
    )

    dates = sorted(active_map.get(timetable.pk, set()))
    return [item for item in dates if item not in cancelled_dates]


def _build_teacher_journal_rows(queryset):
    today = timezone.localdate()
    rows = []
    for index, lesson in enumerate(queryset, start=1):
        session_dates = _get_timetable_session_dates(lesson, up_to_date=today)
        latest_date = session_dates[-1] if session_dates else None
        is_open = latest_date == today and not _is_teacher_attendance_locked(lesson, today)
        attendance_count = Attendance.objects.filter(
            timetable=lesson,
            date=today,
        ).count() if latest_date == today else 0
        student_count = lesson.group.students.count()

        rows.append(
            {
                "index": index,
                "id": lesson.pk,
                "group_name": lesson.group.name,
                "subject_name": lesson.subject.name,
                "lesson_kind": _get_lesson_kind_label(lesson),
                "academic_year": lesson.semester.academic_year.name if lesson.semester and lesson.semester.academic_year_id else "—",
                "semester_label": f"{lesson.semester.number}-semestr" if lesson.semester_id else "—",
                "latest_date": latest_date,
                "student_count": student_count,
                "marked_count": attendance_count,
                "is_open": is_open,
            }
        )
    return rows


def _build_teacher_journal_detail_context(timetable):
    today = timezone.localdate()
    session_dates = _get_timetable_session_dates(timetable, up_to_date=today)
    visible_dates = session_dates[-4:]
    editable_date = today if today in visible_dates and not _is_teacher_attendance_locked(timetable, today) else None

    attendance_map = {
        (item.student_id, item.date): {
            "status": item.status,
            "absence_kind": item.absence_kind,
        }
        for item in Attendance.objects.filter(
            timetable=timetable,
            date__in=visible_dates,
        )
    }
    excused_hours_map = {
        row["student_id"]: row["total"] * 2
        for row in Attendance.objects.filter(
            timetable=timetable,
            status="absent",
            absence_kind=AttendanceAbsenceKind.EXCUSED,
        )
        .values("student_id")
        .annotate(total=Count("id"))
    }
    unexcused_hours_map = {
        row["student_id"]: row["total"] * 2
        for row in Attendance.objects.filter(
            timetable=timetable,
            status="absent",
            absence_kind=AttendanceAbsenceKind.UNEXCUSED,
        )
        .values("student_id")
        .annotate(total=Count("id"))
    }
    absent_count_map = {
        row["student_id"]: row["total"]
        for row in Attendance.objects.filter(
            timetable=timetable,
            status="absent",
        )
        .values("student_id")
        .annotate(total=Count("id"))
    }

    students = timetable.group.students.select_related("user").order_by(
        "user__first_name", "user__last_name", "student_id", "id"
    )
    student_rows = []
    for index, student in enumerate(students, start=1):
        statuses = []
        for current_date in visible_dates:
            record = attendance_map.get((student.pk, current_date))
            status = record["status"] if record else None
            absence_kind = record["absence_kind"] if record else ""
            if current_date == editable_date and status is None:
                status = "present"
            statuses.append(
                {
                    "date": current_date,
                    "status": status,
                    "absence_kind": absence_kind,
                    "is_editable": current_date == editable_date,
                    "value": (
                        "excused"
                        if status == "absent" and absence_kind == AttendanceAbsenceKind.EXCUSED
                        else "unexcused"
                        if status == "absent"
                        else "present"
                    ),
                }
            )

        student_rows.append(
            {
                "index": index,
                "id": student.pk,
                "name": student.user.get_full_name() or student.user.username,
                "student_id": student.student_id or "—",
                "excused_hours": excused_hours_map.get(student.pk, 0),
                "unexcused_hours": unexcused_hours_map.get(student.pk, 0),
                "absent_sessions": absent_count_map.get(student.pk, 0),
                "statuses": statuses,
            }
        )

    return {
        "journal_timetable": timetable,
        "journal_dates": visible_dates,
        "editable_date": editable_date,
        "journal_students": student_rows,
        "journal_info": {
            "group_name": timetable.group.name,
            "subject_name": timetable.subject.name,
            "lesson_kind": _get_lesson_kind_label(timetable),
            "teacher_name": timetable.teacher.user.get_full_name() or timetable.teacher.user.username,
            "semester_label": f"{timetable.semester.number}-semestr" if timetable.semester_id else "—",
            "academic_year": timetable.semester.academic_year.name if timetable.semester and timetable.semester.academic_year_id else "—",
            "time_label": PAIR_TIME_MAP.get(timetable.pair, timetable.get_pair_display()),
            "pair_number": timetable.pair,
        },
    }


def _build_timetable_attendance_mark_context(timetable, target_date):
    students = timetable.group.students.select_related("user").order_by(
        "user__first_name", "user__last_name", "student_id", "id"
    )
    attendance_map = {
        item.student_id: item
        for item in Attendance.objects.filter(
            timetable=timetable,
            date=target_date,
        )
    }
    active_dates = set(_get_timetable_session_dates(timetable, up_to_date=target_date))
    is_cancelled = LessonCancellation.objects.filter(timetable=timetable, date=target_date).exists()
    is_editable = (
        target_date == timezone.localdate()
        and target_date in active_dates
        and not is_cancelled
        and not _is_teacher_attendance_locked(timetable, target_date)
    )
    total_component_hours = _get_timetable_component_total_hours(timetable)
    absent_count_map = {
        row["student_id"]: row["total"]
        for row in Attendance.objects.filter(
            timetable=timetable,
            status="absent",
        )
        .values("student_id")
        .annotate(total=Count("id"))
    }

    student_rows = []
    for index, student in enumerate(students, start=1):
        current_record = attendance_map.get(student.pk)
        absent_hours = absent_count_map.get(student.pk, 0) * 2
        absence_percent = round((absent_hours / total_component_hours) * 100, 2) if total_component_hours else 0
        student_rows.append(
            {
                "index": index,
                "id": student.pk,
                "name": student.user.get_full_name() or student.user.username,
                "student_id": student.student_id or "—",
                "is_present": current_record.status == "present" if current_record else True,
                "lesson_kind": _get_lesson_kind_label(timetable),
                "absence_percent": absence_percent,
            }
        )

    return {
        "mark_timetable": timetable,
        "mark_date": target_date,
        "mark_is_editable": is_editable,
        "mark_students": student_rows,
        "mark_info": {
            "group_name": timetable.group.name,
            "subject_name": timetable.subject.name,
            "lesson_kind": _get_lesson_kind_label(timetable),
            "teacher_name": timetable.teacher.user.get_full_name() or timetable.teacher.user.username,
            "time_label": PAIR_TIME_MAP.get(timetable.pair, timetable.get_pair_display()),
        },
    }


@login_required
def group_list(request):
    groups = Group.objects.all()
    return render(request, "academics/group_list.html", {"groups": groups})


def _infer_study_mode(*parts):
    haystack = " ".join(str(part or "").lower() for part in parts)
    if "sirtqi" in haystack:
        return "Sirtqi"
    if "kechki" in haystack:
        return "Kechki"
    if "masof" in haystack:
        return "Masofaviy"
    return "Kunduzgi"


def _build_subject_curriculum_title(group, semester):
    major = getattr(group, "major", None)
    academic_year_name = getattr(getattr(semester, "academic_year", None), "name", "")
    study_mode = _infer_study_mode(getattr(major, "name", ""), getattr(group, "name", ""))

    if major and academic_year_name:
        return f"{major.name} {academic_year_name} ({study_mode.lower()})"
    if major:
        return f"{major.name} ({study_mode.lower()})"
    if academic_year_name:
        return f"{academic_year_name} ({study_mode.lower()})"
    return f"O'quv reja biriktirilmagan ({study_mode.lower()})"


@login_required
def subject_list(request):
    schedules = Timetable.objects.select_related(
        "group__major__faculty",
        "subject",
        "semester__academic_year",
        "teacher__user",
    ).order_by(
        "subject__name",
        "group__name",
        "semester__academic_year__name",
        "semester__number",
    )
    teacher_profile = getattr(request.user, "teacher_profile", None)
    current_year = AcademicYear.objects.filter(is_current=True).first()
    selected_year = request.GET.get("year", "")
    selected_semester = request.GET.get("semester", "")
    selected_group = request.GET.get("group", "")
    selected_subject = request.GET.get("subject", "")

    if request.user.role == "teacher":
        if teacher_profile:
            schedules = schedules.filter(teacher=teacher_profile)
        else:
            schedules = schedules.none()
    elif request.user.role == "student" and hasattr(request.user, "student_profile"):
        student_group = request.user.student_profile.group
        if student_group:
            schedules = schedules.filter(group=student_group)
        else:
            schedules = schedules.none()

    scoped_schedules = schedules

    year_options = AcademicYear.objects.filter(semesters__schedules__in=scoped_schedules).distinct().order_by("-name")
    if not selected_year and current_year and year_options.filter(pk=current_year.pk).exists():
        selected_year = str(current_year.pk)
    if selected_year:
        schedules = schedules.filter(semester__academic_year_id=selected_year)

    semester_options = (
        Semester.objects.filter(schedules__in=scoped_schedules)
        .select_related("academic_year")
        .distinct()
        .order_by("-academic_year__name", "number")
    )
    if selected_year:
        semester_options = semester_options.filter(academic_year_id=selected_year)
    if selected_semester:
        schedules = schedules.filter(semester_id=selected_semester)

    group_options = Group.objects.filter(schedules__in=schedules).distinct().order_by("name")
    if selected_group:
        schedules = schedules.filter(group_id=selected_group)

    subject_options = Subject.objects.filter(schedules__in=schedules).distinct().order_by("name")
    if selected_subject:
        schedules = schedules.filter(subject_id=selected_subject)

    if request.user.role == "student" and hasattr(request.user, "student_profile"):
        student_group = request.user.student_profile.group
        student_cards = []
        seen_keys = set()
        for schedule in schedules:
            key = (schedule.subject_id, schedule.semester_id)
            if key in seen_keys:
                continue
            seen_keys.add(key)

            curriculum = None
            if student_group and getattr(student_group, "major_id", None):
                curriculum = Curriculum.objects.filter(
                    major_id=student_group.major_id,
                    subject_id=schedule.subject_id,
                    semester_id=schedule.semester_id,
                ).first()

            total_hours = (
                (curriculum.lecture_hours + curriculum.practice_hours + curriculum.laboratory_hours)
                if curriculum
                else max(schedule.subject.credits * 30, 0)
            )
            credits_value = float(schedule.subject.credits or 0)
            student_cards.append(
                {
                    "subject_name": schedule.subject.name,
                    "type_label": "Majburiy",
                    "total_hours": total_hours,
                    "credits_label": f"{credits_value:.1f}",
                    "assignments_label": "0 / 0",
                    "resources_count": total_hours // 5 if total_hours else 0,
                    "progress_score": 0,
                    "semester_label": f"{schedule.semester.number}-semestr",
                    "academic_year": schedule.semester.academic_year.name if schedule.semester.academic_year_id else "—",
                }
            )

        student_cards.sort(key=lambda row: row["subject_name"])

        return render(
            request,
            "academics/student_subject_list.html",
            {
                "subject_cards": student_cards,
                "semester_options": semester_options,
                "selected_semester": str(selected_semester or ""),
                "student_group_label": student_group.name if student_group else "Guruh yo'q",
            },
        )

    subject_rows = []
    seen_keys = set()
    for schedule in schedules:
        key = (schedule.group_id, schedule.subject_id, schedule.semester_id)
        if key in seen_keys:
            continue
        seen_keys.add(key)

        major = getattr(schedule.group, "major", None)
        faculty = getattr(major, "faculty", None)
        study_mode = _infer_study_mode(getattr(major, "name", ""), schedule.group.name)
        subject_rows.append(
            {
                "subject_name": schedule.subject.name,
                "group_name": schedule.group.name,
                "curriculum_title": _build_subject_curriculum_title(schedule.group, schedule.semester),
                "faculty_name": faculty.name if faculty else "Fakultet ko'rsatilmagan",
                "education_type": f"Bakalavr / {study_mode}",
                "grading_type": "Kredit baholash tizimi",
                "semester_label": f"{schedule.semester.number}-semestr",
                "academic_year": schedule.semester.academic_year.name if schedule.semester.academic_year_id else "—",
            }
        )

    paginator = Paginator(subject_rows, 10)
    page_obj = paginator.get_page(request.GET.get("page"))
    start_index = (page_obj.number - 1) * paginator.per_page + 1 if paginator.count else 0
    end_index = start_index + len(page_obj.object_list) - 1 if paginator.count else 0

    paginated_rows = []
    for offset, row in enumerate(page_obj.object_list, start=start_index or 1):
        row_data = dict(row)
        row_data["index"] = offset
        paginated_rows.append(row_data)

    return render(
        request,
        "academics/subject_list.html",
        {
            "subject_rows": paginated_rows,
            "page_obj": page_obj,
            "year_options": year_options,
            "semester_options": semester_options,
            "group_options": group_options,
            "subject_options": subject_options,
            "selected_year": str(selected_year or ""),
            "selected_semester": str(selected_semester or ""),
            "selected_group": str(selected_group or ""),
            "selected_subject": str(selected_subject or ""),
            "results_label": f"{start_index}-{end_index} / jami {paginator.count} ta" if paginator.count else "0-0 / jami 0 ta",
        },
    )


@login_required
def grade_create(request):
    form = GradeForm(request.POST or None)
    if request.method == "POST" and form.is_valid():
        grade = form.save()
        calculate_gpa(grade.student)
        return redirect("subject_list")
    return render(request, "academics/grade_form.html", {"form": form})


@login_required
def attendance_list(request):
    if request.user.role == "admin":
        qs = Attendance.objects.select_related(
            "student__user", "student__group", "student__faculty", "subject", "timetable__teacher__user"
        ).order_by("-date")
        date_from = request.GET.get("date_from", "")
        date_to = request.GET.get("date_to", "")
        group_id = request.GET.get("group", "")
        subject_id = request.GET.get("subject", "")
        status_filter = request.GET.get("status", "")
        search_query = request.GET.get("q", "").strip()
        admin_view = request.GET.get("admin_view", "summary")

        if date_from:
            qs = qs.filter(date__gte=date_from)
        if date_to:
            qs = qs.filter(date__lte=date_to)
        if group_id:
            qs = qs.filter(student__group_id=group_id)
        if subject_id:
            qs = qs.filter(subject_id=subject_id)
        if status_filter:
            qs = qs.filter(status=status_filter)
        if search_query:
            qs = qs.filter(
                Q(student__user__first_name__icontains=search_query)
                | Q(student__user__last_name__icontains=search_query)
                | Q(student__user__username__icontains=search_query)
                | Q(student__group__name__icontains=search_query)
                | Q(subject__name__icontains=search_query)
                | Q(timetable__teacher__user__first_name__icontains=search_query)
                | Q(timetable__teacher__user__last_name__icontains=search_query)
            )

        total_records = qs.count()
        present_count = qs.filter(status="present").count()
        absent_count = qs.filter(status="absent").count()
        attendance_rate = round((present_count / total_records) * 100, 1) if total_records else 0

        group_summary_map = defaultdict(lambda: {"group_name": "—", "total": 0, "present": 0, "absent": 0})
        subject_summary_map = defaultdict(lambda: {"subject_name": "—", "total": 0, "present": 0, "absent": 0})
        student_risk_map = defaultdict(lambda: {"student_name": "—", "group_name": "—", "absent": 0, "total": 0})

        for record in qs:
            group_name = record.student.group.name if record.student and record.student.group_id else "Guruh belgilanmagan"
            subject_name = record.subject.name if record.subject_id else "Fan belgilanmagan"
            student_name = record.student.user.get_full_name() or record.student.user.username

            group_row = group_summary_map[group_name]
            group_row["group_name"] = group_name
            group_row["total"] += 1
            group_row["present"] += int(record.status == "present")
            group_row["absent"] += int(record.status == "absent")

            subject_row = subject_summary_map[subject_name]
            subject_row["subject_name"] = subject_name
            subject_row["total"] += 1
            subject_row["present"] += int(record.status == "present")
            subject_row["absent"] += int(record.status == "absent")

            student_row = student_risk_map[record.student_id]
            student_row["student_name"] = student_name
            student_row["group_name"] = group_name
            student_row["absent"] += int(record.status == "absent")
            student_row["total"] += 1

        group_summary = []
        for row in group_summary_map.values():
            row["rate"] = round((row["present"] / row["total"]) * 100, 1) if row["total"] else 0
            group_summary.append(row)
        group_summary.sort(key=lambda row: (-row["absent"], row["group_name"]))

        subject_summary = []
        for row in subject_summary_map.values():
            row["rate"] = round((row["present"] / row["total"]) * 100, 1) if row["total"] else 0
            subject_summary.append(row)
        subject_summary.sort(key=lambda row: (-row["absent"], row["subject_name"]))

        risk_students = []
        for row in student_risk_map.values():
            if row["absent"]:
                row["rate"] = round((row["absent"] / row["total"]) * 100, 1) if row["total"] else 0
                risk_students.append(row)
        risk_students.sort(key=lambda row: (-row["absent"], -row["rate"], row["student_name"]))

        paginator = Paginator(qs, 20)
        page_number = request.GET.get("page", 1)
        page_obj = paginator.get_page(page_number)

        return render(
            request,
            "attendance/attendance_list.html",
            {
                "admin_mode": True,
                "admin_view": admin_view,
                "attendances": page_obj,
                "page_obj": page_obj,
                "paginator": paginator,
                "group_summary": group_summary[:10],
                "subject_summary": subject_summary[:10],
                "risk_students": risk_students[:10],
                "present_count": present_count,
                "absent_count": absent_count,
                "total_records": total_records,
                "attendance_rate": attendance_rate,
                "group_options": Group.objects.order_by("name"),
                "subject_options": Subject.objects.order_by("name"),
                "selected_group": group_id,
                "selected_subject": subject_id,
                "selected_status": status_filter,
                "date_from": date_from,
                "date_to": date_to,
                "search_query": search_query,
                "active_filters_count": sum(1 for value in [date_from, date_to, group_id, subject_id, status_filter, search_query] if value),
            },
        )

    if request.user.role == "teacher":
        teacher = getattr(request.user, "teacher_profile", None)
        journal_qs = _get_teacher_journal_queryset(teacher)
        year_options = AcademicYear.objects.filter(
            semesters__schedules__teacher=teacher
        ).distinct().order_by("-name")
        selected_year = request.GET.get("year", "")
        if selected_year:
            journal_qs = journal_qs.filter(semester__academic_year_id=selected_year)
            semester_options = Semester.objects.filter(
                schedules__teacher=teacher,
                academic_year_id=selected_year,
            ).select_related("academic_year").distinct().order_by("number")
        else:
            semester_options = Semester.objects.filter(
                schedules__teacher=teacher
            ).select_related("academic_year").distinct().order_by("-academic_year__name", "number")

        selected_semester = request.GET.get("semester", "")
        if selected_semester:
            journal_qs = journal_qs.filter(semester_id=selected_semester)

        journal_rows = _build_teacher_journal_rows(journal_qs)
        paginator = Paginator(journal_rows, 15)
        page_number = request.GET.get("page", 1)
        page_obj = paginator.get_page(page_number)

        return render(
            request,
            "attendance/teacher_attendance_list.html",
            {
                "teacher_journals": page_obj,
                "page_obj": page_obj,
                "paginator": paginator,
                "year_options": year_options,
                "semester_options": semester_options,
                "selected_year": selected_year,
                "selected_semester": selected_semester,
            },
        )

    qs = Attendance.objects.select_related(
        "student__user", "student__group", "student__faculty", "subject", "timetable__teacher__user", "timetable__semester"
    ).order_by("-date")

    if request.user.role == "student" and hasattr(request.user, "student_profile"):
        student_profile = request.user.student_profile
        qs = qs.filter(student=student_profile)
    else:
        qs = qs.none()

    semester_options = Semester.objects.none()
    selected_semester = request.GET.get("semester", "")
    selected_subject = request.GET.get("subject", "")

    if request.user.role == "student" and hasattr(request.user, "student_profile"):
        group = getattr(request.user.student_profile, "group", None)
        if group:
            semester_options = (
                Semester.objects.filter(schedules__group=group)
                .select_related("academic_year")
                .distinct()
                .order_by("-academic_year__name", "number")
            )
        current_semester = Semester.objects.filter(is_current=True).first()
        if not selected_semester and current_semester and semester_options.filter(pk=current_semester.pk).exists():
            selected_semester = str(current_semester.pk)
        elif not selected_semester:
            first_semester = semester_options.first()
            selected_semester = str(first_semester.pk) if first_semester else ""

    if selected_semester:
        qs = qs.filter(timetable__semester_id=selected_semester)
    if selected_subject:
        qs = qs.filter(subject_id=selected_subject)

    grouped_mode = request.GET.get("view", "subject") == "subject"

    absent_qs = qs.filter(status="absent")
    present_count = qs.filter(status="present").count()
    absent_count = absent_qs.count()
    excused_count = absent_qs.filter(absence_kind=AttendanceAbsenceKind.EXCUSED).count()
    unexcused_count = absent_qs.filter(absence_kind=AttendanceAbsenceKind.UNEXCUSED).count()
    total_records = present_count + absent_count
    total_hours = absent_qs.count() * 2
    present_hours = present_count * 2
    absent_hours = absent_count * 2
    excused_hours = excused_count * 2
    unexcused_hours = unexcused_count * 2
    attendance_rate = round((present_count / total_records) * 100, 1) if total_records else 0

    subject_summary = []
    if grouped_mode:
        grouped_rows = {}
        for record in absent_qs:
            subject_id = record.subject_id
            if subject_id not in grouped_rows:
                grouped_rows[subject_id] = {
                    "subject_id": subject_id,
                    "subject": record.subject,
                    "teacher_names": set(),
                    "lecture_hours": 0,
                    "practice_hours": 0,
                    "laboratory_hours": 0,
                    "absent_hours": 0,
                    "excused_hours": 0,
                    "unexcused_hours": 0,
                    "last_date": record.date,
                }

            teacher_name = (
                record.timetable.teacher.user.get_full_name()
                if record.timetable and record.timetable.teacher_id
                else "—"
            )
            grouped_rows[subject_id]["teacher_names"].add(teacher_name)
            grouped_rows[subject_id]["absent_hours"] += 2

            lesson_kind = _get_lesson_kind_label(record.timetable) if record.timetable else ""
            if lesson_kind == "Amaliy":
                grouped_rows[subject_id]["practice_hours"] += 2
            elif lesson_kind == "Laboratoriya":
                grouped_rows[subject_id]["laboratory_hours"] += 2
            else:
                grouped_rows[subject_id]["lecture_hours"] += 2

            if record.absence_kind == AttendanceAbsenceKind.EXCUSED:
                grouped_rows[subject_id]["excused_hours"] += 2
            else:
                grouped_rows[subject_id]["unexcused_hours"] += 2
            if record.date > grouped_rows[subject_id]["last_date"]:
                grouped_rows[subject_id]["last_date"] = record.date

        subject_summary = list(grouped_rows.values())
        for row in subject_summary:
            row["teacher_name"] = ", ".join(sorted(row["teacher_names"])) if row["teacher_names"] else "—"
            row["total_hours"] = row["absent_hours"]
        subject_summary.sort(key=lambda row: row["subject"].name)

    paginator = Paginator(absent_qs, 25)
    page_number = request.GET.get("page", 1)
    page_obj = paginator.get_page(page_number)
    current_semester = semester_options.filter(pk=selected_semester).first() if selected_semester else Semester.objects.filter(is_current=True).first()
    if current_semester:
        semester_label = f"{current_semester.number}-semestr"
    else:
        first_record = absent_qs.first() or qs.first()
        semester_label = (
            f"{first_record.timetable.semester.number}-semestr"
            if first_record and first_record.timetable and first_record.timetable.semester_id
            else "Davomat tarixi"
        )

    return render(
        request,
        "attendance/attendance_list.html",
        {
            "attendances": page_obj,
            "page_obj": page_obj,
            "paginator": paginator,
            "grouped_mode": grouped_mode,
            "subject_summary": subject_summary,
            "total_records": total_records,
            "present_count": present_count,
            "absent_count": absent_count,
            "total_hours": total_hours,
            "present_hours": present_hours,
            "absent_hours": absent_hours,
            "excused_hours": excused_hours,
            "unexcused_hours": unexcused_hours,
            "attendance_rate": attendance_rate,
            "semester_label": semester_label,
            "semester_options": semester_options,
            "selected_semester": str(selected_semester or ""),
            "selected_subject": str(selected_subject or ""),
            "student_group_label": request.user.student_profile.group.name if getattr(request.user.student_profile, "group", None) else "Guruh yo'q",
        }
    )


@login_required
def attendance_journal_detail(request, pk):
    if request.user.role != "teacher":
        raise PermissionDenied

    teacher = getattr(request.user, "teacher_profile", None)
    timetable = get_object_or_404(
        Timetable.objects.select_related("group", "subject", "teacher__user", "semester__academic_year"),
        pk=pk,
        teacher=teacher,
    )
    context = _build_teacher_journal_detail_context(timetable)

    return render(
        request,
        "attendance/teacher_attendance_detail.html",
        context,
    )


@login_required
def timetable_attendance_mark(request, pk):
    if request.user.role != "teacher":
        raise PermissionDenied

    teacher = getattr(request.user, "teacher_profile", None)
    timetable = get_object_or_404(
        Timetable.objects.select_related("group", "subject", "teacher__user", "semester__academic_year"),
        pk=pk,
        teacher=teacher,
    )

    raw_date = request.POST.get("date") or request.GET.get("date")
    try:
        target_date = date.fromisoformat(raw_date) if raw_date else timezone.localdate()
    except ValueError:
        target_date = timezone.localdate()

    context = _build_timetable_attendance_mark_context(timetable, target_date)

    if request.method == "POST":
        if not context["mark_is_editable"]:
            raise PermissionDenied("Ushbu dars bo'yicha davomat oynasi yopilgan.")

        checked_ids = {int(value) for value in request.POST.getlist("present_students") if value.isdigit()}
        students = timetable.group.students.select_related("user").order_by(
            "user__first_name", "user__last_name", "student_id", "id"
        )
        for student in students:
            is_present = student.pk in checked_ids
            Attendance.objects.update_or_create(
                student=student,
                timetable=timetable,
                date=target_date,
                defaults={
                    "subject": timetable.subject,
                    "status": "present" if is_present else "absent",
                    "absence_kind": "" if is_present else AttendanceAbsenceKind.UNEXCUSED,
                },
            )

        messages.success(request, "Davomat saqlandi.")
        return redirect(f"{reverse('timetable_attendance_mark', args=[timetable.pk])}?date={target_date.isoformat()}")

    return render(
        request,
        "attendance/timetable_attendance_mark.html",
        context,
    )


@login_required
def attendance_create(request):
    _ensure_admin(request)
    form = AttendanceForm(request.POST or None)
    if request.method == "POST" and form.is_valid():
        form.save()
        return redirect("attendance_list")
    return render(request, "attendance/attendance_create.html", {"form": form})


@login_required
def attendance_report(request):
    _ensure_admin(request)
    present_count = Attendance.objects.filter(status="present").count()
    absent_count = Attendance.objects.filter(status="absent").count()
    late_count = Attendance.objects.filter(status="late").count()

    return render(
        request,
        "attendance/attendance_report.html",
        {
            "present_count": present_count,
            "absent_count": absent_count,
            "late_count": late_count,
        }
    )


@login_required
def timetable_list(request):
    """Admin uchun premium, qolganlar uchun oddiy dars jadvali."""

    if request.user.role != "admin":
        if request.user.role == "student":
            context = _build_student_week_context(
                student=getattr(request.user, "student_profile", None),
                selected_semester_id=request.GET.get("semester", ""),
                selected_week=request.GET.get("week", ""),
            )
            return render(request, "academics/student_timetable.html", context)
        elif request.user.role == "teacher":
            teacher = getattr(request.user, "teacher_profile", None)
            context = _build_teacher_month_context(
                teacher=teacher,
                selected_semester_id=request.GET.get("semester", ""),
                selected_month=request.GET.get("month", ""),
            ) if teacher else {
                "teacher_schedule": Timetable.objects.none(),
                "weekday_columns": [],
                "month_grid": [],
                "month_label": "",
                "current_month": "",
                "prev_month": "",
                "next_month": "",
                "semester_options": Semester.objects.none(),
                "selected_semester": None,
                "selected_semester_id": "",
                "total_lessons": 0,
            }
            return render(request, "academics/teacher_timetable.html", context)
        else:
            schedules = Timetable.objects.none()
            return render(request, "academics/timetable_list.html", {"schedules": schedules})

    schedules = (
        Timetable.objects.all()
        .select_related("group__major__faculty", "subject", "teacher__user", "semester")
        .order_by("group__name", "weekday", "pair")
    )

    group_options = list(schedules.values_list("group__id", "group__name").distinct())
    selected_group_id = request.GET.get("group")
    selected_day = request.GET.get("day", "")
    search_query = request.GET.get("q", "").strip()
    if selected_group_id is None:
        selected_group_id = ""
    selected_group_name = ""
    if selected_group_id:
        for group_id, group_name in group_options:
            if str(group_id) == str(selected_group_id):
                selected_group_name = group_name
                break

    context_title = (
        f"{selected_group_name} ko'rinishi" if selected_group_name else "Barcha guruhlar ko'rinishi"
    )

    today = timezone.localdate()
    week_start, days = _build_week_days(today)
    grid, list_rows, cancellations = _build_admin_week_context(
        schedules,
        days,
        selected_group_id=selected_group_id,
        selected_day=selected_day,
        search_query=search_query,
    )

    pairs = get_lesson_pairs()

    week_number = today.isocalendar().week
    week_type = "Yuqori" if week_number % 2 == 1 else "Quyi"

    day_options = [
        {"value": "", "label": "Barcha kunlar"},
        {"value": Weekday.MONDAY, "label": "Dushanba"},
        {"value": Weekday.TUESDAY, "label": "Seshanba"},
        {"value": Weekday.WEDNESDAY, "label": "Chorshanba"},
        {"value": Weekday.THURSDAY, "label": "Payshanba"},
        {"value": Weekday.FRIDAY, "label": "Juma"},
        {"value": Weekday.SATURDAY, "label": "Shanba"},
        {"value": Weekday.SUNDAY, "label": "Yakshanba"},
    ]

    stats = {
        "groups_count": schedules.values("group_id").distinct().count(),
        "teachers_count": schedules.values("teacher_id").distinct().count(),
        "lessons_count": len(list_rows),
        "selected_group_count": sum(len(grouped) for day in grid.values() for grouped in day.values()),
        "cancelled_count": len(cancellations),
    }
    paginator = Paginator(list_rows, 20)
    page_number = request.GET.get("page", 1)
    page_obj = paginator.get_page(page_number)
    current_query = request.GET.urlencode()
    current_full_path = request.get_full_path()
    active_filters_count = sum(
        1 for value in [selected_group_id, selected_day, search_query] if value
    )

    return render(request, "academics/timetable_premium.html", {
        "grid": grid,
        "days": days,
        "pairs": pairs,
        "week_type": week_type,
        "context_title": context_title,
        "is_admin_view": True,
        "stats": stats,
        "group_options": group_options,
        "selected_group_id": str(selected_group_id or ""),
        "selected_day": selected_day,
        "search_query": search_query,
        "day_options": day_options,
        "filtered_schedules": page_obj,
        "displayed_lessons_count": len(page_obj),
        "page_obj": page_obj,
        "current_query": current_query,
        "current_full_path": current_full_path,
        "active_filters_count": active_filters_count,
        "week_start": week_start,
    })


@login_required
def timetable_create(request):
    _ensure_admin(request)

    next_url = _get_safe_next_url(request)

    form = TimetableForm(request.POST or None)
    if request.method == "POST" and form.is_valid():
        form.save()
        messages.success(request, "Yangi dars jadvalga qo'shildi.")
        return redirect(next_url)
    return render(
        request,
        "academics/timetable_form.html",
        {
            "form": form,
            "form_title": "Yangi dars qo'shish",
            "submit_label": "Saqlash",
            "next_url": next_url,
        },
    )


@login_required
def timetable_update(request, pk):
    _ensure_admin(request)

    timetable = get_object_or_404(Timetable, pk=pk)
    next_url = _get_safe_next_url(request)
    form = TimetableForm(request.POST or None, instance=timetable)
    if request.method == "POST" and form.is_valid():
        form.save()
        messages.success(request, "Dars jadvali yangilandi.")
        return redirect(next_url)

    return render(
        request,
        "academics/timetable_form.html",
        {
            "form": form,
            "form_title": "Dars jadvalini tahrirlash",
            "submit_label": "Yangilash",
            "timetable": timetable,
            "next_url": next_url,
        },
    )


@login_required
def timetable_delete(request, pk):
    _ensure_admin(request)

    timetable = get_object_or_404(
        Timetable.objects.select_related("group", "subject", "teacher__user"),
        pk=pk,
    )
    next_url = _get_safe_next_url(request)

    if request.method == "POST":
        timetable.delete()
        messages.success(request, "Dars jadvaldan olib tashlandi.")
        return redirect(next_url)

    return render(
        request,
        "academics/timetable_confirm_delete.html",
        {"timetable": timetable, "next_url": next_url},
    )


@login_required
def lesson_cancellation_create(request, pk):
    _ensure_admin(request)

    timetable = get_object_or_404(
        Timetable.objects.select_related("group", "subject", "teacher__user"),
        pk=pk,
    )
    next_url = _get_safe_next_url(request)
    initial = {"date": request.GET.get("date")}

    form = LessonCancellationForm(request.POST or None, initial=initial)
    if request.method == "POST" and form.is_valid():
        cancellation, created = LessonCancellation.objects.get_or_create(
            timetable=timetable,
            date=form.cleaned_data["date"],
            defaults={"reason": form.cleaned_data.get("reason", "")},
        )
        if not created:
            cancellation.reason = form.cleaned_data.get("reason", "")
            cancellation.save(update_fields=["reason", "up_on"])
        messages.success(request, "Tanlangan sana uchun dars bekor qilindi.")
        return redirect(next_url)

    return render(
        request,
        "academics/lesson_cancellation_form.html",
        {
            "form": form,
            "timetable": timetable,
            "next_url": next_url,
        },
    )


@login_required
def lesson_cancellation_delete(request, pk):
    _ensure_admin(request)

    cancellation = get_object_or_404(
        LessonCancellation.objects.select_related("timetable__group", "timetable__subject", "timetable__teacher__user"),
        pk=pk,
    )
    next_url = _get_safe_next_url(request)

    if request.method == "POST":
        cancellation.delete()
        messages.success(request, "Darsni bekor qilish bekor qilindi.")
        return redirect(next_url)

    return render(
        request,
        "academics/timetable_confirm_delete.html",
        {
            "timetable": cancellation.timetable,
            "next_url": next_url,
            "delete_title": "Bekor qilish yozuvini o'chirish",
            "delete_prompt": f"{cancellation.date:%d.%m.%Y} sanadagi bekor qilish yozuvini o‘chirmoqchimisiz?",
            "delete_meta_date": cancellation.date,
            "delete_meta_reason": cancellation.reason,
            "confirm_label": "Bekor qilishni o'chirish",
        },
    )


@login_required
def timetable_autocomplete(request, field_name):
    _ensure_admin(request)

    query = request.GET.get("q", "").strip()
    group_id = request.GET.get("group")
    subject_id = request.GET.get("subject")

    if field_name == "group":
        queryset = Group.objects.order_by("name")
        if query:
            queryset = queryset.filter(name__icontains=query)
        results = [{"id": obj.pk, "label": obj.name} for obj in queryset[:20]]
    elif field_name == "subject":
        queryset = Subject.objects.order_by("name")
        if group_id:
            queryset = queryset.filter(group__id=group_id)
        if query:
            queryset = queryset.filter(name__icontains=query)
        queryset = queryset.distinct()
        results = [{"id": obj.pk, "label": obj.name} for obj in queryset[:20]]
    elif field_name == "teacher":
        queryset = TeacherProfile.objects.select_related("user").order_by(
            "user__first_name", "user__last_name", "user__username"
        )
        if subject_id:
            queryset = queryset.filter(subjects__id=subject_id)
        if group_id:
            queryset = queryset.filter(
                Q(subjects__group__id=group_id) | Q(schedules__group__id=group_id)
            )
        if query:
            queryset = queryset.filter(
                Q(user__first_name__icontains=query)
                | Q(user__last_name__icontains=query)
                | Q(user__username__icontains=query)
            )
        queryset = queryset.distinct()
        results = [
            {"id": obj.pk, "label": obj.user.get_full_name() or obj.user.username}
            for obj in queryset[:20]
        ]
    elif field_name == "semester":
        queryset = Semester.objects.select_related("academic_year").order_by("-academic_year__name", "number")
        if query:
            semester_filter = Q(academic_year__name__icontains=query)
            if query.isdigit():
                semester_filter |= Q(number=int(query))
            queryset = queryset.filter(semester_filter)
        results = [{"id": obj.pk, "label": str(obj)} for obj in queryset[:20]]
    else:
        return JsonResponse({"results": []})

    return JsonResponse({"results": results})
