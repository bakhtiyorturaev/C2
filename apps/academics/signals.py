from django.db.models.signals import post_save, post_delete
from django.dispatch import receiver

from .models import Grade
from .services import calculate_gpa


@receiver([post_save, post_delete], sender=Grade)
def grade_changed(sender, instance, **kwargs):
    calculate_gpa(instance.student)