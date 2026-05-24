from django.db import migrations, models


def populate_absence_kind(apps, schema_editor):
    Attendance = apps.get_model("academics", "Attendance")
    Attendance.objects.filter(status="absent").update(absence_kind="unexcused")


def clear_absence_kind(apps, schema_editor):
    Attendance = apps.get_model("academics", "Attendance")
    Attendance.objects.update(absence_kind="")


class Migration(migrations.Migration):
    dependencies = [
        ("academics", "0006_alter_academicyear_options_alter_attendance_options_and_more"),
    ]

    operations = [
        migrations.AddField(
            model_name="attendance",
            name="absence_kind",
            field=models.CharField(blank=True, choices=[("excused", "Sababli"), ("unexcused", "Sababsiz")], default="", max_length=20),
        ),
        migrations.RunPython(populate_absence_kind, clear_absence_kind),
    ]
