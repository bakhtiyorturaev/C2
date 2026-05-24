from functools import wraps
from django.core.exceptions import PermissionDenied


# ==========================================
# 🔐 ROLE CHECK FUNCTIONS
# ==========================================

def is_admin(user):
    return user.is_authenticated and user.role == "admin"


def is_student(user):
    return user.is_authenticated and user.role == "student"


# ==========================================
# 🔐 DECORATOR STYLE PERMISSIONS
# ==========================================

def admin_required(view_func):
    @wraps(view_func)
    def wrapper(request, *args, **kwargs):
        if not is_admin(request.user):
            raise PermissionDenied("Admin huquqi talab qilinadi.")
        return view_func(request, *args, **kwargs)
    return wrapper


def student_required(view_func):
    @wraps(view_func)
    def wrapper(request, *args, **kwargs):
        if not is_student(request.user):
            raise PermissionDenied("Bu sahifa faqat talabalar uchun.")
        return view_func(request, *args, **kwargs)
    return wrapper


# ==========================================
# 🔐 OBJECT LEVEL PERMISSION
# ==========================================

def is_own_profile(user, obj):
    """
    Student faqat o'z profilini ko'ra oladi.
    """
    if user.role == "student":
        return obj.user == user
    return True


