from werkzeug.security import generate_password_hash, check_password_hash
from app.repositories import user_repo


def register_customer(full_name, email, phone, password, address=None):
    existing = user_repo.find_by_email(email)
    if existing:
        raise ValueError("Email sudah terdaftar. Silakan masuk menggunakan akun Anda.")
    pw_hash = generate_password_hash(password)
    user_id = user_repo.create_user(
        full_name=full_name.strip(),
        email=email.strip().lower(),
        phone=phone.strip(),
        password_hash=pw_hash,
        role="customer",
        address=address.strip() if address else None,
    )
    return user_repo.find_by_id(user_id)


def authenticate(email, password):
    user = user_repo.find_by_email(email.strip().lower())
    if not user or not user.get("password_hash"):
        return None
    if not check_password_hash(user["password_hash"], password):
        return None
    return user
