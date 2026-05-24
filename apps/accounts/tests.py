from django.contrib.auth import get_user_model
from django.test import TestCase
from django.urls import reverse

from apps.academics.models import Group


class TeacherDashboardTests(TestCase):
    def test_teacher_dashboard_renders_hemis_sections(self):
        user_model = get_user_model()
        teacher_user = user_model.objects.create_user(
            username="dashboard_teacher",
            password="pass1234",
            role="teacher",
            first_name="Ali",
            last_name="Oqituvchi",
        )

        self.client.force_login(teacher_user)
        response = self.client.get(reverse("teacher_dashboard"))

        self.assertEqual(response.status_code, 200)
        self.assertContains(response, "Mashg'ulotlar")
        self.assertContains(response, "Nazoratlar")
        self.assertContains(response, "Davomat jurnali")


class StudentDashboardTests(TestCase):
    def test_student_dashboard_hides_promo_tiles_and_renders_hemis_layout(self):
        user_model = get_user_model()
        student_user = user_model.objects.create_user(
            username="dashboard_student",
            password="pass1234",
            role="student",
            first_name="Hasan",
            last_name="Talaba",
        )
        group = Group.objects.create(name="ITK 22-01")
        student_profile = student_user.student_profile
        student_profile.group = group
        student_profile.save(update_fields=["group", "up_on"])

        self.client.force_login(student_user)
        response = self.client.get(reverse("student_dashboard"))

        self.assertEqual(response.status_code, 200)
        self.assertContains(response, "Dashboard")
        self.assertContains(response, "Topshiriqlar")
        self.assertContains(response, "Davomat")
        self.assertContains(response, "GPA")
        self.assertContains(response, "Oy")
        self.assertContains(response, "Hafta")
        self.assertContains(response, "Jami oylik qoldirilgan dars soati")
        self.assertNotContains(response, "QR Davomat")
        self.assertNotContains(response, "HEMIS AI")

    def test_student_dashboard_can_switch_attendance_to_week_view(self):
        user_model = get_user_model()
        student_user = user_model.objects.create_user(
            username="dashboard_student_week",
            password="pass1234",
            role="student",
            first_name="Husan",
            last_name="Talaba",
        )
        group = Group.objects.create(name="ITK 22-02")
        student_profile = student_user.student_profile
        student_profile.group = group
        student_profile.save(update_fields=["group", "up_on"])

        self.client.force_login(student_user)
        response = self.client.get(reverse("student_dashboard"), {"attendance_view": "week"})

        self.assertEqual(response.status_code, 200)
        self.assertContains(response, "Jami haftalik qoldirilgan dars soati")
