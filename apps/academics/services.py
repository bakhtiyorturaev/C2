
from .models import Grade

def get_student_grades(student):
    return Grade.objects.filter(student=student).select_related("subject")


def calculate_average_score(student) -> float:
    from django.db.models import Sum, F
    data = (
        Grade.objects.filter(student=student)
        .aggregate(
            total_weighted=Sum(F("score") * F("subject__credits")),
            total_credits=Sum("subject__credits")
        )
    )
    weighted_sum = data.get("total_weighted") or 0.0
    total_credits = data.get("total_credits") or 0
    
    if total_credits == 0:
        return 0.0
    return weighted_sum / total_credits


def calculate_gpa(student) -> float:
    """
    GPA = Sum(Grade * Credits) / Sum(Credits) / 20.
    """
    avg_score = calculate_average_score(student)
    gpa = round(avg_score / 20, 2)
    student.gpa = gpa
    student.save(update_fields=["gpa"])
    return gpa


