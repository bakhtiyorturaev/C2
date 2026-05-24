import calendar
from datetime import timedelta

from django.db.models import Q
from django.utils import timezone

from apps.academics.models import (
    AcademicYear,
    Attendance,
    Cafedra,
    Curriculum,
    Faculty,
    Grade,
    Group,
    Major,
    Semester,
    Subject,
    Timetable,
)
from apps.accounts.models import StudentProfile, User
from core.constants import AttendanceStatus, UserRole, Weekday


WEEKDAY_LABELS = {
    Weekday.MONDAY: "Dushanba",
    Weekday.TUESDAY: "Seshanba",
    Weekday.WEDNESDAY: "Chorshanba",
    Weekday.THURSDAY: "Payshanba",
    Weekday.FRIDAY: "Juma",
    Weekday.SATURDAY: "Shanba",
    Weekday.SUNDAY: "Yakshanba",
}

MONTH_SHORT_LABELS = {
    1: "yan",
    2: "fev",
    3: "mar",
    4: "apr",
    5: "may",
    6: "iun",
    7: "iyul",
    8: "avg",
    9: "sen",
    10: "okt",
    11: "noy",
    12: "dek",
}

SHORT_WEEKDAY_LABELS = {
    Weekday.MONDAY: "Dush",
    Weekday.TUESDAY: "Sesh",
    Weekday.WEDNESDAY: "Chor",
    Weekday.THURSDAY: "Pay",
    Weekday.FRIDAY: "Jum",
    Weekday.SATURDAY: "Shan",
}


def get_dashboard_route(user):
    if user.role == UserRole.ADMIN:
        return "/admin/"
    if user.role == UserRole.TEACHER:
        return "teacher_dashboard"
    return "student_dashboard"


def get_today_weekday():
    weekday_map = {
        0: Weekday.MONDAY,
        1: Weekday.TUESDAY,
        2: Weekday.WEDNESDAY,
        3: Weekday.THURSDAY,
        4: Weekday.FRIDAY,
        5: Weekday.SATURDAY,
        6: Weekday.SUNDAY,
    }
    return weekday_map[timezone.localdate().weekday()]


def _format_short_date(value):
    return f"{value.day}-{MONTH_SHORT_LABELS.get(value.month, value.month)}"


def _admin_url(app_label, model_name, action="changelist", object_id=None):
    base = f"/admin/{app_label}/{model_name}/"
    if action == "add":
        return f"{base}add/"
    if action == "change" and object_id is not None:
        return f"{base}{object_id}/change/"
    return base


def _build_admin_stats():
    return [
        {
            "label": "Foydalanuvchilar",
            "value": User.objects.count(),
            "sub": "Login va rollar boshqaruvi",
            "icon": "bi-people",
            "tone": "primary",
        },
        {
            "label": "Talabalar",
            "value": StudentProfile.objects.count(),
            "sub": "Talaba profillari va biriktirishlar",
            "icon": "bi-mortarboard",
            "tone": "accent",
        },
        {
            "label": "O'qituvchilar",
            "value": User.objects.filter(role=UserRole.TEACHER).count(),
            "sub": "Fan va jadvalga ulangan kadrlar",
            "icon": "bi-person-badge",
            "tone": "success",
        },
        {
            "label": "Guruhlar",
            "value": Group.objects.count(),
            "sub": "Akademik oqim va tarkib",
            "icon": "bi-diagram-3",
            "tone": "danger",
        },
        {
            "label": "Fanlar",
            "value": Subject.objects.count(),
            "sub": "Fan katalogi va kreditlar",
            "icon": "bi-journal-richtext",
            "tone": "primary",
        },
        {
            "label": "Jadval yozuvlari",
            "value": Timetable.objects.count(),
            "sub": "Dars joylashuvi va juftliklar",
            "icon": "bi-calendar3",
            "tone": "accent",
        },
    ]


def _build_admin_quick_actions():
    return [
        {
            "title": "Yangi foydalanuvchi",
            "text": "Login va rolni darhol ochish",
            "url": _admin_url("accounts", "user", "add"),
            "icon": "bi-person-plus",
        },
        {
            "title": "Yangi guruh",
            "text": "Akademik guruh yaratish",
            "url": _admin_url("academics", "group", "add"),
            "icon": "bi-diagram-3",
        },
        {
            "title": "Yangi fan",
            "text": "Fan va kredit ma'lumotini kiritish",
            "url": _admin_url("academics", "subject", "add"),
            "icon": "bi-journal-plus",
        },
        {
            "title": "Jadval qo'shish",
            "text": "Darsni tez biriktirish oynasi",
            "url": "/academics/timetable/create/",
            "icon": "bi-calendar-plus",
        },
        {
            "title": "Davomat kiritish",
            "text": "Bir martalik davomat yozuvi",
            "url": "/academics/attendance/create/",
            "icon": "bi-clipboard-plus",
        },
        {
            "title": "Django admin",
            "text": "To'liq CRUD va barcha modellar",
            "url": "/admin/",
            "icon": "bi-shield-lock",
        },
    ]


def _build_admin_sections():
    return [
        {
            "title": "Foydalanuvchilar",
            "description": "Login, rol va profilga oid barcha CRUD amallar.",
            "items": [
                {
                    "label": "Foydalanuvchilar",
                    "count": User.objects.count(),
                    "workspace_url": "/users/",
                    "admin_url": _admin_url("accounts", "user"),
                    "add_url": _admin_url("accounts", "user", "add"),
                },
                {
                    "label": "Talabalar",
                    "count": StudentProfile.objects.count(),
                    "workspace_url": _admin_url("accounts", "studentprofile"),
                    "admin_url": _admin_url("accounts", "studentprofile"),
                    "add_url": _admin_url("accounts", "studentprofile", "add"),
                },
                {
                    "label": "O'qituvchilar",
                    "count": User.objects.filter(role=UserRole.TEACHER).count(),
                    "workspace_url": _admin_url("accounts", "teacherprofile"),
                    "admin_url": _admin_url("accounts", "teacherprofile"),
                    "add_url": _admin_url("accounts", "teacherprofile", "add"),
                },
            ],
        },
        {
            "title": "Akademik jarayon",
            "description": "Jadval, davomat va fanlar bilan tez ishlash.",
            "items": [
                {
                    "label": "Jadval",
                    "count": Timetable.objects.count(),
                    "workspace_url": "/academics/timetable/",
                    "admin_url": _admin_url("academics", "timetable"),
                    "add_url": "/academics/timetable/create/",
                },
                {
                    "label": "Davomat",
                    "count": Attendance.objects.count(),
                    "workspace_url": "/academics/attendance/",
                    "admin_url": _admin_url("academics", "attendance"),
                    "add_url": "/academics/attendance/create/",
                },
                {
                    "label": "Fanlar",
                    "count": Subject.objects.count(),
                    "workspace_url": "/academics/subjects/",
                    "admin_url": _admin_url("academics", "subject"),
                    "add_url": _admin_url("academics", "subject", "add"),
                },
                {
                    "label": "O'quv reja",
                    "count": Curriculum.objects.count(),
                    "workspace_url": _admin_url("academics", "curriculum"),
                    "admin_url": _admin_url("academics", "curriculum"),
                    "add_url": _admin_url("academics", "curriculum", "add"),
                },
            ],
        },
        {
            "title": "Struktura",
            "description": "Fakultet, yo'nalish, guruh va semestr sozlamalari.",
            "items": [
                {
                    "label": "Fakultetlar",
                    "count": Faculty.objects.count(),
                    "workspace_url": _admin_url("academics", "faculty"),
                    "admin_url": _admin_url("academics", "faculty"),
                    "add_url": _admin_url("academics", "faculty", "add"),
                },
                {
                    "label": "Yo'nalishlar",
                    "count": Major.objects.count(),
                    "workspace_url": _admin_url("academics", "major"),
                    "admin_url": _admin_url("academics", "major"),
                    "add_url": _admin_url("academics", "major", "add"),
                },
                {
                    "label": "Guruhlar",
                    "count": Group.objects.count(),
                    "workspace_url": "/academics/groups/",
                    "admin_url": _admin_url("academics", "group"),
                    "add_url": _admin_url("academics", "group", "add"),
                },
                {
                    "label": "Kafedralar",
                    "count": Cafedra.objects.count(),
                    "workspace_url": _admin_url("academics", "cafedra"),
                    "admin_url": _admin_url("academics", "cafedra"),
                    "add_url": _admin_url("academics", "cafedra", "add"),
                },
                {
                    "label": "Semestrlar",
                    "count": Semester.objects.count(),
                    "workspace_url": _admin_url("academics", "semester"),
                    "admin_url": _admin_url("academics", "semester"),
                    "add_url": _admin_url("academics", "semester", "add"),
                },
            ],
        },
    ]


def _build_admin_setup_checks(current_semester):
    checks = [
        {
            "label": "Guruhga biriktirilmagan talabalar",
            "count": StudentProfile.objects.filter(group__isnull=True).count(),
            "description": "Talaba profilida group maydoni bo'sh qolgan.",
            "url": _admin_url("accounts", "studentprofile"),
            "action_label": "Talabalarni ochish",
        },
        {
            "label": "Teacher profilsiz o'qituvchi userlar",
            "count": User.objects.filter(role=UserRole.TEACHER, teacher_profile__isnull=True).count(),
            "description": "Teacher rol bor, lekin teacher profile yaratilmagan.",
            "url": _admin_url("accounts", "user"),
            "action_label": "Userlarni ochish",
        },
        {
            "label": "Yo'nalishsiz guruhlar",
            "count": Group.objects.filter(major__isnull=True).count(),
            "description": "Guruh yaratilgan, lekin major bilan bog'lanmagan.",
            "url": "/academics/groups/",
            "action_label": "Guruhlarni ochish",
        },
        {
            "label": "O'qituvchisiz fanlar",
            "count": Subject.objects.filter(teachers__isnull=True).distinct().count(),
            "description": "Fan mavjud, lekin hech bir teacher biriktirilmagan.",
            "url": "/academics/subjects/",
            "action_label": "Fanlarni ochish",
        },
        {
            "label": "Guruhsiz fanlar",
            "count": Subject.objects.filter(group__isnull=True).distinct().count(),
            "description": "Fan group bilan ulanmagan, shuning uchun taqsimot to'liq emas.",
            "url": "/academics/subjects/",
            "action_label": "Fanlarni ochish",
        },
        {
            "label": "Xonasiz jadval yozuvlari",
            "count": Timetable.objects.filter(Q(room__isnull=True) | Q(room="")).count(),
            "description": "Timetable yozuvi bor, lekin auditoriya ko'rsatilmagan.",
            "url": "/academics/timetable/",
            "action_label": "Jadvalni ochish",
        },
    ]

    if not current_semester:
        checks.insert(
            0,
            {
                "label": "Joriy semestr belgilanmagan",
                "count": 1,
                "description": "Tizimda hozirgi semestr aniqlanmagan.",
                "url": _admin_url("academics", "semester"),
                "action_label": "Semestrlarni ochish",
            },
        )

    return [item for item in checks if item["count"]]


def build_student_dashboard_context(user, attendance_view="month"):
    student = user.student_profile
    today = timezone.localdate()
    today_weekday = get_today_weekday()
    current_semester = Semester.objects.filter(is_current=True).select_related("academic_year").first()
    current_year = AcademicYear.objects.filter(is_current=True).first()
    selected_attendance_view = attendance_view if attendance_view in {"week", "month"} else "month"

    today_lessons = (
        Timetable.objects.filter(group=student.group, weekday=today_weekday)
        .select_related("subject", "teacher__user", "semester")
        .order_by("pair")
    )

    attendance_qs = Attendance.objects.filter(student=student)
    present_count = attendance_qs.filter(status=AttendanceStatus.PRESENT).count()
    absent_count = attendance_qs.filter(status=AttendanceStatus.ABSENT).count()
    total_attendance = present_count + absent_count
    attendance_rate = round((present_count / total_attendance) * 100) if total_attendance else 0

    week_start = today - timedelta(days=today.weekday())
    week_end = week_start + timedelta(days=5)
    week_days = [week_start + timedelta(days=index) for index in range(6)]
    weekly_absence_dates = attendance_qs.filter(
        status=AttendanceStatus.ABSENT,
        date__range=(week_start, week_end),
    )
    weekly_attendance = []
    weekly_absent_hours = 0
    weekly_segment_hours = []
    for day in week_days:
        absent_records = weekly_absence_dates.filter(date=day).count()
        absent_hours = absent_records * 2
        weekly_absent_hours += absent_hours
        weekly_segment_hours.append(absent_hours)
        weekday_value = str(day.isoweekday())
        weekly_attendance.append(
            {
                "label": SHORT_WEEKDAY_LABELS.get(weekday_value, day.strftime("%a")),
                "hours": absent_hours,
                "is_current_period": day == today,
            }
        )
    max_weekly_absent_hours = max(weekly_segment_hours) if weekly_segment_hours else 0
    for item in weekly_attendance:
        item["bar_percent"] = int((item["hours"] / max_weekly_absent_hours) * 100) if max_weekly_absent_hours else 0

    month_start = today.replace(day=1)
    month_last_day = calendar.monthrange(today.year, today.month)[1]
    month_end = today.replace(day=month_last_day)
    monthly_absence_dates = attendance_qs.filter(
        status=AttendanceStatus.ABSENT,
        date__range=(month_start, month_end),
    )
    monthly_attendance = []
    monthly_absent_hours = 0
    monthly_segment_hours = []
    for start_day in range(1, month_last_day + 1, 7):
        end_day = min(start_day + 6, month_last_day)
        segment_start = today.replace(day=start_day)
        segment_end = today.replace(day=end_day)
        absent_records = monthly_absence_dates.filter(date__range=(segment_start, segment_end)).count()
        absent_hours = absent_records * 2
        monthly_absent_hours += absent_hours
        monthly_segment_hours.append(absent_hours)
        monthly_attendance.append(
            {
                "label": f"{start_day}-{MONTH_SHORT_LABELS.get(today.month, today.month)} — {end_day}-{MONTH_SHORT_LABELS.get(today.month, today.month)}",
                "hours": absent_hours,
                "is_current_period": segment_start <= today <= segment_end,
            }
        )
    max_monthly_absent_hours = max(monthly_segment_hours) if monthly_segment_hours else 0
    for item in monthly_attendance:
        item["bar_percent"] = int((item["hours"] / max_monthly_absent_hours) * 100) if max_monthly_absent_hours else 0

    attendance_range_label = (
        f"{_format_short_date(week_start)} — {_format_short_date(week_end)}"
        if selected_attendance_view == "week"
        else f"{_format_short_date(month_start)} — {_format_short_date(month_end)}"
    )
    attendance_periods = weekly_attendance if selected_attendance_view == "week" else monthly_attendance
    attendance_total_hours = weekly_absent_hours if selected_attendance_view == "week" else monthly_absent_hours
    attendance_total_label = (
        "Jami haftalik qoldirilgan dars soati"
        if selected_attendance_view == "week"
        else "Jami oylik qoldirilgan dars soati"
    )

    semesters = (
        Semester.objects.filter(grades__student=student)
        .distinct()
        .select_related("academic_year")
        .order_by("-academic_year__name", "-number")
    )

    gpa_history = []
    for sem in semesters:
        sem_grades = Grade.objects.filter(student=student, semester=sem).select_related("subject")
        if not sem_grades.exists():
            continue

        weighted_sum = sum(grade.score * grade.subject.credits for grade in sem_grades)
        total_credits = sum(grade.subject.credits for grade in sem_grades)
        debt_grades = [grade for grade in sem_grades if grade.score < 60]
        sem_gpa = round((weighted_sum / total_credits) / 20, 2) if total_credits else 0
        gpa_history.append(
            {
                "year": sem.academic_year.name,
                "semester": sem.number,
                "course": (sem.number + 1) // 2,
                "gpa": sem_gpa,
                "credits": total_credits,
                "grade_count": sem_grades.count(),
                "debt_count": len(debt_grades),
                "debt_credits": sum(grade.subject.credits for grade in debt_grades),
            }
        )

    latest_gpa = gpa_history[0]["gpa"] if gpa_history else round(student.gpa or 0, 2)

    return {
        "student": student,
        "today_label": WEEKDAY_LABELS[today_weekday],
        "today_lessons": today_lessons,
        "today_lessons_count": today_lessons.count(),
        "present_count": present_count,
        "absent_count": absent_count,
        "attendance_rate": attendance_rate,
        "current_semester": current_semester,
        "current_year": current_year,
        "today_date_label": _format_short_date(today),
        "current_semester_label": f"{current_semester.number}-semestr" if current_semester else "-",
        "current_group_label": student.group.name if student.group else "Guruh yo'q",
        "selected_attendance_view": selected_attendance_view,
        "attendance_range_label": attendance_range_label,
        "attendance_periods": attendance_periods,
        "attendance_total_hours": attendance_total_hours,
        "attendance_total_label": attendance_total_label,
        "gpa_history": gpa_history,
        "overall_gpa": round(student.gpa or 0, 2),
        "latest_gpa": latest_gpa,
    }


def build_admin_dashboard_context():
    current_semester = Semester.objects.filter(is_current=True).select_related("academic_year").first()
    setup_checks = _build_admin_setup_checks(current_semester)

    return {
        "stats_cards": _build_admin_stats(),
        "quick_actions": _build_admin_quick_actions(),
        "current_semester": current_semester,
        "admin_sections": _build_admin_sections(),
        "setup_checks": setup_checks,
        "setup_checks_total": sum(item["count"] for item in setup_checks),
    }


def build_teacher_dashboard_context(user):
    teacher = getattr(user, "teacher_profile", None)
    schedule_qs = Timetable.objects.none()
    groups_count = 0
    teacher_journal_count = 0
    grade_records_count = 0

    if teacher:
        schedule_qs = (
            Timetable.objects.filter(teacher=teacher)
            .select_related("group", "subject", "semester")
            .order_by("weekday", "pair")
        )
        groups_count = schedule_qs.values("group_id").distinct().count()
        teacher_journal_count = (
            schedule_qs.values("group_id", "subject_id", "semester_id", "pair").distinct().count()
        )
        grade_records_count = Grade.objects.filter(subject__teachers=teacher).distinct().count()

    return {
        "teacher": teacher,
        "today_label": WEEKDAY_LABELS[get_today_weekday()],
        "today_lessons": schedule_qs.filter(weekday=get_today_weekday())[:6],
        "assigned_subjects": teacher.subjects.count() if teacher else 0,
        "groups_count": groups_count,
        "weekly_lessons": schedule_qs.count(),
        "teacher_journal_count": teacher_journal_count,
        "grade_records_count": grade_records_count,
    }
