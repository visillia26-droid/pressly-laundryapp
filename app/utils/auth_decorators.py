from functools import wraps
from flask import session, redirect, url_for, flash, request


def login_required(f):
    @wraps(f)
    def decorated(*args, **kwargs):
        if "user_id" not in session:
            flash("Silakan masuk terlebih dahulu untuk mengakses halaman ini.", "warning")
            return redirect(url_for("auth.login", next=request.full_path))
        return f(*args, **kwargs)
    return decorated


def role_required(*roles):
    def decorator(f):
        @wraps(f)
        def decorated(*args, **kwargs):
            if "user_id" not in session:
                flash("Silakan masuk terlebih dahulu.", "warning")
                return redirect(url_for("auth.login", next=request.full_path))
            if session.get("user_role") not in roles:
                flash("Anda tidak memiliki izin untuk mengakses halaman tersebut.", "error")
                return redirect(url_for("main.index"))
            return f(*args, **kwargs)
        return decorated
    return decorator
