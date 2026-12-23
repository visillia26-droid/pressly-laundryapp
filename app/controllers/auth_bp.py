from flask import Blueprint, render_template, request, redirect, url_for, session, flash
from app.services import auth_service

auth_bp = Blueprint("auth", __name__)


@auth_bp.route("/login", methods=["GET", "POST"])
def login():
    if "user_id" in session:
        if session.get("user_role") in ("admin", "cashier"):
            return redirect(url_for("admin.dashboard"))
        return redirect(url_for("main.index"))

    if request.method == "POST":
        email = request.form.get("email", "").strip()
        password = request.form.get("password", "")
        user = auth_service.authenticate(email, password)
        if not user:
            flash("Email atau kata sandi salah.", "error")
            return render_template("auth/login.html", email=email)

        session["user_id"] = user["id"]
        session["user_name"] = user["full_name"]
        session["user_email"] = user["email"]
        session["user_phone"] = user["phone"]
        session["user_role"] = user["role"]
        session["user_address"] = user.get("address") or ""

        flash(f"Selamat datang kembali, {user['full_name']}!", "success")
        next_url = request.args.get("next")
        if next_url and next_url.startswith("/"):
            return redirect(next_url)
        if user["role"] in ("admin", "cashier"):
            return redirect(url_for("admin.dashboard"))
        return redirect(url_for("main.index"))

    return render_template("auth/login.html")


@auth_bp.route("/register", methods=["GET", "POST"])
def register():
    if request.method == "POST":
        full_name = request.form.get("full_name", "").strip()
        email = request.form.get("email", "").strip()
        phone = request.form.get("phone", "").strip()
        address = request.form.get("address", "").strip()
        password = request.form.get("password", "")
        confirm = request.form.get("confirm_password", "")

        if not full_name or not email or not phone or not password:
            flash("Mohon lengkapi semua kolom wajib.", "error")
            return render_template("auth/register.html")
        if password != confirm:
            flash("Konfirmasi kata sandi tidak cocok.", "error")
            return render_template("auth/register.html")
        if len(password) < 6:
            flash("Kata sandi minimal 6 karakter.", "error")
            return render_template("auth/register.html")

        try:
            user = auth_service.register_customer(full_name, email, phone, password, address)
            session["user_id"] = user["id"]
            session["user_name"] = user["full_name"]
            session["user_email"] = user["email"]
            session["user_phone"] = user["phone"]
            session["user_role"] = user["role"]
            session["user_address"] = user.get("address") or ""
            flash("Akun berhasil dibuat! Selamat datang di Pressly LaundryApp.", "success")
            return redirect(url_for("main.index"))
        except ValueError as exc:
            flash(str(exc), "error")

    return render_template("auth/register.html")


@auth_bp.route("/logout")
def logout():
    session.clear()
    flash("Anda telah keluar dari akun.", "info")
    return redirect(url_for("main.index"))
