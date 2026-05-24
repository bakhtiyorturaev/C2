from django import forms
from .models import Group, Subject, Grade, Attendance, Timetable, LessonCancellation, Curriculum


class GroupForm(forms.ModelForm):
    class Meta:
        model = Group
        fields = ["name"]


class SubjectForm(forms.ModelForm):
    class Meta:
        model = Subject
        fields = ["name", "group", "teachers", "credits"]


class GradeForm(forms.ModelForm):
    class Meta:
        model = Grade
        fields = ["student", "subject", "score", "semester"]


class AttendanceForm(forms.ModelForm):
    class Meta:
        model = Attendance
        fields = ["student", "subject", "date", "status", "absence_kind"]

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        for field in self.fields.values():
            field.widget.attrs.setdefault("class", "form-control")


class TimetableForm(forms.ModelForm):
    autocomplete_field_names = ("group", "subject", "teacher", "semester")

    class Meta:
        model = Timetable
        fields = ["group", "subject", "teacher", "semester", "weekday", "pair", "room"]

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)

        self.fields["group"].queryset = Group.objects.order_by("name")
        self.fields["subject"].queryset = Subject.objects.order_by("name")
        self.fields["teacher"].queryset = self.fields["teacher"].queryset.select_related("user").order_by(
            "user__first_name", "user__last_name", "user__username"
        )
        self.fields["semester"].queryset = self.fields["semester"].queryset.select_related("academic_year").order_by(
            "-academic_year__name", "number"
        )

        for name, field in self.fields.items():
            if name in self.autocomplete_field_names:
                field.widget = forms.HiddenInput()
                field.initial_label = self._get_initial_label(name, field)
            else:
                field.widget.attrs.setdefault("class", "form-control")

    def _get_initial_label(self, name, field):
        raw_value = None
        if self.is_bound:
            raw_value = self.data.get(self.add_prefix(name))
        elif self.initial.get(name):
            raw_value = self.initial.get(name)
        elif getattr(self.instance, "pk", None):
            raw_value = getattr(self.instance, f"{name}_id", None)

        if not raw_value:
            return ""

        obj = field.queryset.filter(pk=raw_value).first()
        if not obj:
            return ""

        if name == "teacher":
            return obj.user.get_full_name() or obj.user.username
        return str(obj)

    def clean(self):
        cleaned_data = super().clean()
        group = cleaned_data.get("group")
        subject = cleaned_data.get("subject")
        semester = cleaned_data.get("semester")

        if not group or not subject or not semester:
            return cleaned_data

        if not getattr(group, "major_id", None):
            self.add_error("group", "Tanlangan guruh uchun yo'nalish biriktirilmagan.")
            return cleaned_data

        curriculum = Curriculum.objects.filter(
            major_id=group.major_id,
            subject=subject,
            semester=semester,
        ).first()

        if not curriculum:
            raise forms.ValidationError(
                "Bu jadval uchun avval yo'nalish, fan va semestr bo'yicha o'quv reja soatlarini kiriting."
            )

        total_hours = curriculum.lecture_hours + curriculum.practice_hours + curriculum.laboratory_hours
        if total_hours <= 0:
            raise forms.ValidationError(
                "Tanlangan fan uchun o'quv reja soatlari 0 dan katta bo'lishi kerak."
            )

        return cleaned_data

    def validate_unique(self):
        """
        Keep timetable slot validation explicit so updates can reuse their own
        current slot without being treated as a duplicate.
        """
        required_fields = ("group", "semester", "weekday", "pair")
        if any(self.errors.get(field) for field in required_fields):
            return

        cleaned = getattr(self, "cleaned_data", {})
        if not all(cleaned.get(field) for field in required_fields):
            return

        conflict_qs = Timetable.objects.filter(
            group=cleaned["group"],
            semester=cleaned["semester"],
            weekday=cleaned["weekday"],
            pair=cleaned["pair"],
        )

        if self.instance.pk:
            conflict_qs = conflict_qs.exclude(pk=self.instance.pk)

        if conflict_qs.exists():
            self.add_error(
                None,
                "Tanlangan guruh, semestr, hafta kuni va juftlik uchun dars jadvali allaqachon mavjud.",
            )


class LessonCancellationForm(forms.ModelForm):
    class Meta:
        model = LessonCancellation
        fields = ["date", "reason"]

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        for field in self.fields.values():
            field.widget.attrs.setdefault("class", "form-control")
