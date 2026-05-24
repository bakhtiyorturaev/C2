from django.core.management.base import BaseCommand
from apps.academics.models import Curriculum, Timetable


class Command(BaseCommand):
    help = "Mavjud timetable yozuvlari uchun curriculum soatlarini yaratadi yoki to'ldiradi."

    def handle(self, *args, **options):
        created_count = 0
        updated_count = 0
        skipped_count = 0

        seen_keys = set()
        schedules = Timetable.objects.select_related("group__major", "subject", "semester").order_by(
            "group_id", "subject_id", "semester_id"
        )

        for timetable in schedules:
            if not timetable.group_id or not timetable.subject_id or not timetable.semester_id:
                skipped_count += 1
                continue

            major = getattr(timetable.group, "major", None)
            if not major:
                skipped_count += 1
                continue

            key = (major.pk, timetable.subject_id, timetable.semester_id)
            if key in seen_keys:
                continue
            seen_keys.add(key)

            credits = max(int(timetable.subject.credits or 0), 1)
            defaults = {
                "lecture_hours": credits * 10,
                "practice_hours": credits * 8,
                "laboratory_hours": 0,
            }

            curriculum, created = Curriculum.objects.get_or_create(
                major=major,
                subject=timetable.subject,
                semester=timetable.semester,
                defaults=defaults,
            )

            if created:
                created_count += 1
                continue

            total_hours = (
                curriculum.lecture_hours
                + curriculum.practice_hours
                + curriculum.laboratory_hours
            )
            if total_hours <= 0:
                curriculum.lecture_hours = defaults["lecture_hours"]
                curriculum.practice_hours = defaults["practice_hours"]
                curriculum.laboratory_hours = defaults["laboratory_hours"]
                curriculum.save(
                    update_fields=["lecture_hours", "practice_hours", "laboratory_hours", "up_on"]
                )
                updated_count += 1

        self.stdout.write(
            self.style.SUCCESS(
                f"Curriculum backfill yakunlandi: created={created_count}, updated={updated_count}, skipped={skipped_count}"
            )
        )
