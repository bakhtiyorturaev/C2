from datetime import datetime, time, timedelta
from unittest.mock import patch

from django.contrib.auth import get_user_model
from django.test import TestCase
from django.urls import reverse
from django.utils import timezone

from apps.academics.models import AcademicYear, Attendance, Group, Semester, Subject, Timetable


class AttendanceViewTests(TestCase):
    @classmethod
    def setUpTestData(cls):
        cls.today = timezone.localdate()
        start_year = cls.today.year if cls.today.month >= 9 else cls.today.year - 1
        academic_year = AcademicYear.objects.create(
            name=f"{start_year}-{start_year + 1}",
            is_current=True,
        )
        cls.semester = Semester.objects.create(
            academic_year=academic_year,
            number=2 if cls.today.month < 9 else 1,
            is_current=True,
        )

        user_model = get_user_model()
        cls.teacher_user = user_model.objects.create_user(
            username="teacher_1",
            password="pass1234",
            role="teacher",
            first_name="Ali",
            last_name="Oqituvchi",
        )
        cls.other_teacher_user = user_model.objects.create_user(
            username="teacher_2",
            password="pass1234",
            role="teacher",
            first_name="Vali",
            last_name="Oqituvchi",
        )
        cls.teacher = cls.teacher_user.teacher_profile
        cls.other_teacher = cls.other_teacher_user.teacher_profile

        cls.group = Group.objects.create(name="C2-101")
        cls.other_group = Group.objects.create(name="C2-102")

        cls.subject = Subject.objects.create(name="Dasturlash", credits=12)
        cls.other_subject = Subject.objects.create(name="Tarix", credits=12)

        cls.subject.group.add(cls.group)
        cls.other_subject.group.add(cls.other_group)
        cls.subject.teachers.add(cls.teacher)
        cls.other_subject.teachers.add(cls.other_teacher)

        cls.student_user = user_model.objects.create_user(
            username="student_1",
            password="pass1234",
            role="student",
            first_name="Hasan",
            last_name="Talaba",
        )
        cls.second_student_user = user_model.objects.create_user(
            username="student_2",
            password="pass1234",
            role="student",
            first_name="Husan",
            last_name="Talaba",
        )
        cls.other_student_user = user_model.objects.create_user(
            username="student_3",
            password="pass1234",
            role="student",
            first_name="Begzod",
            last_name="Talaba",
        )

        cls.student = cls.student_user.student_profile
        cls.student.group = cls.group
        cls.student.student_id = "ST001"
        cls.student.save(update_fields=["group", "student_id", "up_on"])

        cls.second_student = cls.second_student_user.student_profile
        cls.second_student.group = cls.group
        cls.second_student.student_id = "ST002"
        cls.second_student.save(update_fields=["group", "student_id", "up_on"])

        cls.other_student = cls.other_student_user.student_profile
        cls.other_student.group = cls.other_group
        cls.other_student.student_id = "ST003"
        cls.other_student.save(update_fields=["group", "student_id", "up_on"])

        weekday = str(cls.today.isoweekday())
        cls.lesson = Timetable.objects.create(
            group=cls.group,
            subject=cls.subject,
            teacher=cls.teacher,
            semester=cls.semester,
            weekday=weekday,
            pair="5",
            room="A-101",
        )
        cls.other_lesson = Timetable.objects.create(
            group=cls.other_group,
            subject=cls.other_subject,
            teacher=cls.other_teacher,
            semester=cls.semester,
            weekday=weekday,
            pair="4",
            room="B-202",
        )

        Attendance.objects.create(
            student=cls.student,
            subject=cls.subject,
            timetable=cls.lesson,
            date=cls.today,
            status="present",
        )
        Attendance.objects.create(
            student=cls.student,
            subject=cls.subject,
            timetable=cls.lesson,
            date=cls.today - timedelta(days=1),
            status="absent",
            absence_kind="unexcused",
        )
        Attendance.objects.create(
            student=cls.other_student,
            subject=cls.other_subject,
            timetable=cls.other_lesson,
            date=cls.today,
            status="absent",
        )

    def test_student_sees_only_own_attendance(self):
        self.client.force_login(self.student_user)

        response = self.client.get(reverse("attendance_list"))

        self.assertEqual(response.status_code, 200)
        self.assertContains(response, "Davomat")
        self.assertContains(response, "Dasturlash")
        self.assertNotContains(response, "Tarix")

    def test_student_sees_only_own_timetable(self):
        self.client.force_login(self.student_user)

        response = self.client.get(reverse("timetable_list"))

        self.assertEqual(response.status_code, 200)
        self.assertContains(response, "Dars jadvali")
        self.assertContains(response, "Dasturlash")
        self.assertNotContains(response, "Tarix")

    def test_teacher_can_save_attendance_for_own_active_lesson(self):
        self.client.force_login(self.teacher_user)
        mocked_now = timezone.make_aware(datetime.combine(self.today, time(16, 0)))

        with patch("apps.academics.views.timezone.localtime", return_value=mocked_now):
            response = self.client.post(
                f"{reverse('timetable_attendance_mark', args=[self.lesson.pk])}?date={self.today.isoformat()}",
                {
                    "date": self.today.isoformat(),
                    "present_students": [str(self.student.pk)],
                },
            )

        self.assertEqual(response.status_code, 302)
        self.assertTrue(
            Attendance.objects.filter(
                student=self.second_student,
                timetable=self.lesson,
                date=self.today,
                status="absent",
                absence_kind="unexcused",
            ).exists()
        )

    def test_teacher_cannot_mark_another_teachers_lesson(self):
        self.client.force_login(self.teacher_user)

        response = self.client.get(
            reverse("attendance_journal_detail", args=[self.other_lesson.pk]),
        )

        self.assertEqual(response.status_code, 404)

    def test_teacher_journal_list_renders(self):
        self.client.force_login(self.teacher_user)

        response = self.client.get(reverse("attendance_list"))

        self.assertEqual(response.status_code, 200)
        self.assertContains(response, "Davomat jurnali")
        self.assertContains(response, "Dasturlash")

    def test_teacher_subject_list_renders_hemis_table(self):
        self.client.force_login(self.teacher_user)

        response = self.client.get(reverse("subject_list"))

        self.assertEqual(response.status_code, 200)
        self.assertContains(response, "Fan ma'lumotlari")
        self.assertContains(response, "Semestrni tanlang")
        self.assertContains(response, "Dasturlash")

    def test_teacher_detail_renders_own_journal(self):
        self.client.force_login(self.teacher_user)

        response = self.client.get(
            reverse("attendance_journal_detail", args=[self.lesson.pk]),
        )

        self.assertEqual(response.status_code, 200)
        self.assertContains(response, self.student.user.get_full_name())
        self.assertContains(response, self.group.name)
        self.assertNotContains(response, "Saqlash")

    def test_teacher_timetable_links_to_attendance_detail(self):
        self.client.force_login(self.teacher_user)

        response = self.client.get(reverse("timetable_list"))

        self.assertEqual(response.status_code, 200)
        self.assertContains(response, reverse("timetable_attendance_mark", args=[self.lesson.pk]))

    def test_teacher_cannot_post_to_closed_journal(self):
        self.lesson.pair = "1"
        self.lesson.save(update_fields=["pair"])
        self.client.force_login(self.teacher_user)
        mocked_now = timezone.make_aware(datetime.combine(self.today, time(23, 0)))

        with patch("apps.academics.views.timezone.localtime", return_value=mocked_now):
            response = self.client.post(
                f"{reverse('timetable_attendance_mark', args=[self.lesson.pk])}?date={self.today.isoformat()}",
                {
                    "date": self.today.isoformat(),
                },
            )

        self.assertEqual(response.status_code, 403)
