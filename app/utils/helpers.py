import os
import uuid
from datetime import datetime
from werkzeug.utils import secure_filename
from flask import current_app


STATUS_FLOW = [
    ("menunggu_jemput", "Menunggu Jemput", "local_shipping"),
    ("dicuci", "Dicuci", "local_laundry_service"),
    ("disetrika", "Disetrika", "iron"),
    ("siap_diantar_diambil", "Siap Diantar / Diambil", "inventory_2"),
    ("selesai", "Selesai", "check_circle"),
]

STATUS_LABELS = {
    "menunggu_jemput": "Menunggu Jemput",
    "dicuci": "Dicuci",
    "disetrika": "Disetrika",
    "siap_diantar_diambil": "Siap Diantar / Diambil",
    "selesai": "Selesai",
    "dibatalkan": "Dibatalkan",
}

PAYMENT_STATUS_LABELS = {
    "belum_bayar": "Belum Bayar",
    "menunggu_verifikasi": "Menunggu Verifikasi",
    "lunas": "Lunas",
}

PAYMENT_METHOD_LABELS = {
    "transfer_bank": "Transfer Bank",
    "qris_ewallet": "QRIS / E-Wallet",
    "cod": "Bayar di Tempat (COD)",
}

DELIVERY_TYPE_LABELS = {
    "pickup_delivery": "Jemput & Antar",
    "drop_off_pickup": "Antar Sendiri & Ambil Sendiri",
    "delivery_only": "Antar Sendiri, Kurir Mengantar",
}


def generate_order_code():
    """Generate a unique readable tracking code like LND-2026-4F9A."""
    year = datetime.now().strftime("%Y")
    suffix = uuid.uuid4().hex[:4].upper()
    return f"LND-{year}-{suffix}"


def allowed_file(filename):
    if "." not in filename:
        return False
    ext = filename.rsplit(".", 1)[1].lower()
    return ext in current_app.config["ALLOWED_EXTENSIONS"]


def save_proof_file(file_storage):
    """Validate and save payment proof image, returning relative static path."""
    if not file_storage or not file_storage.filename:
        return None
    if not allowed_file(file_storage.filename):
        raise ValueError("Format file tidak didukung. Gunakan PNG, JPG, JPEG, atau WEBP.")
    ext = file_storage.filename.rsplit(".", 1)[1].lower()
    filename = secure_filename(f"proof_{uuid.uuid4().hex[:12]}.{ext}")
    upload_dir = current_app.config["UPLOAD_FOLDER"]
    os.makedirs(upload_dir, exist_ok=True)
    filepath = os.path.join(upload_dir, filename)
    file_storage.save(filepath)
    return f"uploads/proofs/{filename}"


def format_idr(amount):
    """Format number as Indonesian Rupiah (Rp 15.000)."""
    try:
        val = float(amount or 0)
    except (TypeError, ValueError):
        val = 0.0
    return f"Rp {val:,.0f}".replace(",", ".")


def effective_price(price, discount_percent):
    p = float(price or 0)
    d = float(discount_percent or 0)
    return round(p * (1.0 - d / 100.0), 2)
