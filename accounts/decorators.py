from functools import wraps
from django.core.exceptions import PermissionDenied
from django.shortcuts import redirect
from django.urls import reverse
from django.utils.decorators import method_decorator
from .models import User


def role_required(allowed_roles, redirect_url='accounts:login'):
    def decorator(view_func):
        @wraps(view_func)
        def _wrapped(request, *args, **kwargs):
            if not request.user.is_authenticated:
                return redirect(f"{reverse(redirect_url)}?next={request.get_full_path()}")
            if request.user.role not in allowed_roles:
                raise PermissionDenied
            return view_func(request, *args, **kwargs)
        return _wrapped
    return decorator


def multiple_roles_required(roles, redirect_url='accounts:login'):
    return role_required(roles, redirect_url=redirect_url)


def student_required(view):
    return role_required([User.Role.STUDENT])(view)


def restaurant_owner_required(view):
    return role_required([User.Role.RESTAURANT_OWNER])(view)


def delivery_personnel_required(view):
    return role_required([User.Role.DELIVERY_PERSONNEL])(view)


def admin_required(view):
    return role_required([User.Role.ADMIN])(view)
