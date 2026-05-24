from django.contrib import admin
from django.contrib.auth.admin import UserAdmin

from config.settings import ADMIN_PER_PAGE
from .models import User, StudentProfile, TeacherProfile


class StudentProfileInline(admin.StackedInline):
    model = StudentProfile
    extra = 0
    can_delete = False


class TeacherProfileInline(admin.StackedInline):
    model = TeacherProfile
    extra = 0
    can_delete = False


@admin.register(User)
class CustomUserAdmin(UserAdmin):
    list_display = ("get_full_name","username", "role", "is_active")
    list_filter = ("role", "is_active")

    fieldsets = (
        ("Personal Info", {
            "fields": ("username", "password", "first_name", "last_name", "middle_name", "email", "phone", "role"),
        }),

        ("Permissions", {
            "fields": (
                "is_active",
                "is_staff",
                "is_superuser",
                "groups",
                "user_permissions",
            ),
        }),

        ("Important dates", {
            "fields": ("last_login", "date_joined"),
        }),
    )
    add_fieldsets = (
        (None, {
            "classes": ("wide",),
            "fields": ("username", "first_name", "last_name", "middle_name", "role", "phone", "password1", "password2",
            ),
        }),
    )
    list_per_page = ADMIN_PER_PAGE



@admin.register(StudentProfile)
class StudentProfileAdmin(admin.ModelAdmin):

    list_display = ("get_full_name", "student_id", "gpa", "status")
    search_fields = ("user__username", "student_id")
    list_filter = ("status", "course", "major")
    ordering = ("-cr_on",)

    readonly_fields = ("cr_on", "up_on", "gpa")

    fieldsets = (
        ("Student Info", {
            "fields": (
                "user",
                "student_id",
                "status",
                "group",
                "major",
                "course",
            )
        }),
    )

    add_fieldsets = (
        ("Student Info", {
            "fields": (
                "user",
                "student_id",
                "status",
                "group",
                "major",
                "course",
            )
        }),
    )
    list_per_page = ADMIN_PER_PAGE


    def get_full_name(self, obj):
        return obj.user.get_full_name()

    get_full_name.short_description = "Full Name"



@admin.register(TeacherProfile)
class TeacherProfileAdmin(admin.ModelAdmin):

    list_display = (
        "get_full_name",
        "cafedra_name",
        "position",
        "experience_years",
        "status",
    )

    search_fields = (
        "user__username",
        "user__first_name",
        "user__last_name",
        "cafedra__name",
    )

    list_filter = ("position", "status", "cafedra")

    fieldsets = (
        ("Teacher Info", {
            "fields": (
                "user",
                "cafedra",
                "position",
                "experience_years",
                "status",
            )
        }),
    )
    list_per_page = ADMIN_PER_PAGE


    def get_full_name(self, obj):
        return obj.user.get_full_name()
    get_full_name.short_description = "Full Name"

    def cafedra_name(self, obj):
        return obj.cafedra.name if obj.cafedra else "-"
    cafedra_name.short_description = "Cafedra"
