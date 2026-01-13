from functools import wraps
from django.http import HttpResponseForbidden

def role_required(*roles):
    def decorator(view_func):
        @wraps(view_func)
        def _wrapped(request, *args, **kwargs):
            if not request.user.is_authenticated:
                # login_required se ocupă de redirect; aici doar safety
                return HttpResponseForbidden("Autentificare necesară.")
            if request.user.role not in roles and not request.user.is_superuser:
                return HttpResponseForbidden("Nu ai acces.")
            return view_func(request, *args, **kwargs)
        return _wrapped
    return decorator
