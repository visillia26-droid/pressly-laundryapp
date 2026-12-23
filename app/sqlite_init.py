"""SQLite schema & seed initializer for standalone desktop (.exe) mode."""
import sqlite3
from werkzeug.security import generate_password_hash

SQLITE_SCHEMA = """
CREATE TABLE IF NOT EXISTS users (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    full_name TEXT NOT NULL,
    email TEXT UNIQUE NULL,
    phone TEXT NOT NULL,
    password_hash TEXT NULL,
    role TEXT NOT NULL DEFAULT 'customer',
    address TEXT NULL,
    loyalty_points INTEGER NOT NULL DEFAULT 0,
    is_active INTEGER NOT NULL DEFAULT 1,
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);

CREATE TABLE IF NOT EXISTS services (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    name TEXT NOT NULL,
    category TEXT NOT NULL DEFAULT 'kiloan',
    unit_type TEXT NOT NULL DEFAULT 'kg',
    price REAL NOT NULL,
    discount_percent REAL NOT NULL DEFAULT 0.0,
    estimated_hours INTEGER NOT NULL DEFAULT 48,
    description TEXT NULL,
    image_url TEXT NULL,
    is_active INTEGER NOT NULL DEFAULT 1,
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);

CREATE TABLE IF NOT EXISTS orders (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    order_code TEXT NOT NULL UNIQUE,
    user_id INTEGER NULL REFERENCES users(id) ON DELETE SET NULL,
    created_by_staff_id INTEGER NULL REFERENCES users(id) ON DELETE SET NULL,
    source TEXT NOT NULL DEFAULT 'web',
    customer_name TEXT NOT NULL,
    customer_phone TEXT NOT NULL,
    pickup_address TEXT NULL,
    delivery_type TEXT NOT NULL DEFAULT 'pickup_delivery',
    pickup_schedule DATETIME NULL,
    special_notes TEXT NULL,
    current_status TEXT NOT NULL DEFAULT 'menunggu_jemput',
    estimated_total REAL NOT NULL DEFAULT 0.0,
    actual_total REAL NOT NULL DEFAULT 0.0,
    delivery_fee REAL NOT NULL DEFAULT 0.0,
    payment_status TEXT NOT NULL DEFAULT 'belum_bayar',
    weighed_at DATETIME NULL,
    completed_at DATETIME NULL,
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);

CREATE TABLE IF NOT EXISTS order_items (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    order_id INTEGER NOT NULL REFERENCES orders(id) ON DELETE CASCADE,
    service_id INTEGER NOT NULL REFERENCES services(id) ON DELETE RESTRICT,
    estimated_qty REAL NOT NULL DEFAULT 1.0,
    actual_qty REAL NULL,
    unit_price REAL NOT NULL,
    subtotal REAL NOT NULL DEFAULT 0.0,
    item_notes TEXT NULL
);

CREATE TABLE IF NOT EXISTS order_status_logs (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    order_id INTEGER NOT NULL REFERENCES orders(id) ON DELETE CASCADE,
    status TEXT NOT NULL,
    note TEXT NULL,
    changed_by INTEGER NULL REFERENCES users(id) ON DELETE SET NULL,
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);

CREATE TABLE IF NOT EXISTS payments (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    order_id INTEGER NOT NULL REFERENCES orders(id) ON DELETE CASCADE,
    method TEXT NOT NULL,
    amount REAL NOT NULL,
    proof_url TEXT NULL,
    notes TEXT NULL,
    status TEXT NOT NULL DEFAULT 'pending',
    verified_by INTEGER NULL REFERENCES users(id) ON DELETE SET NULL,
    verified_at DATETIME NULL,
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);

CREATE TABLE IF NOT EXISTS notifications (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    user_id INTEGER NULL REFERENCES users(id) ON DELETE SET NULL,
    order_id INTEGER NULL REFERENCES orders(id) ON DELETE CASCADE,
    channel TEXT NOT NULL DEFAULT 'in_app',
    title TEXT NOT NULL,
    message TEXT NOT NULL,
    is_read INTEGER NOT NULL DEFAULT 0,
    sent_status TEXT NOT NULL DEFAULT 'pending',
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);
"""


def init_sqlite_db(db_path):
    conn = sqlite3.connect(db_path)
    try:
        conn.execute("PRAGMA foreign_keys = ON;")
        conn.executescript(SQLITE_SCHEMA)
        cur = conn.cursor()

        cur.execute("SELECT COUNT(*) FROM services")
        if cur.fetchone()[0] == 0:
            services = [
                ("Cuci Kering Lipat", "kiloan", "kg", 7000.0, 0.0, 24, "Cuci bersih dengan deterjen hipoalergenik, pengeringan mesin, dan lipat rapi per kategori.", "images/stitch/image_2.png"),
                ("Cuci Setrika Uap", "kiloan", "kg", 10000.0, 0.0, 24, "Cuci menyeluruh dipadukan setrika uap presisi agar pakaian kerja & linen bebas kusut.", "images/stitch/image_3.png"),
                ("Dry Clean Jas / Blazer", "satuan", "item", 35000.0, 0.0, 48, "Perawatan khusus bahan sensitif, jas, gaun, dan wol tanpa merusak serat kain.", "images/stitch/image_4.png"),
                ("Cuci Sepatu Sneakers Spa", "satuan", "item", 30000.0, 0.0, 48, "Pembersihan menyeluruh upper, midsole whitening, tali sepatu, dan UV ozone deodorizing.", "images/stitch/image_5.png"),
                ("Cuci Karpet & Permadani", "satuan", "item", 25000.0, 0.0, 72, "Ekstraksi debu mendalam, pencucian higienis, dan pengeringan anti-bau apek.", None),
                ("Paket Express 6 Jam", "promo", "kg", 15000.0, 10.0, 6, "Layanan prioritas selesai di hari yang sama (cuci, kering, setrika, lipat rapi).", None),
                ("Paket Keluarga Hemat 10 Kg", "promo", "package", 85000.0, 15.0, 48, "Bundling cuci setrika hingga 10 kg untuk kebutuhan mingguan keluarga dengan harga hemat.", "images/stitch/image_1.png"),
            ]
            cur.executemany(
                "INSERT INTO services (name, category, unit_type, price, discount_percent, estimated_hours, description, image_url) VALUES (?, ?, ?, ?, ?, ?, ?, ?)",
                services,
            )

        demo_users = [
            ("Admin Pressly", "admin@laundryapp.id", "081200000001", generate_password_hash("admin123"), "admin", "Outlet Pusat Pressly", 0),
            ("Kasir Utama", "kasir@laundryapp.id", "081200000002", generate_password_hash("kasir123"), "cashier", "Outlet Pusat Pressly", 0),
            ("Maya Lin", "maya@laundryapp.id", "081234567890", generate_password_hash("customer123"), "customer", "Jl. Kemang Raya No. 18, Jakarta", 25),
            ("Budi Santoso", "budi@laundryapp.id", "081298765432", generate_password_hash("customer123"), "customer", "Jl. Sudirman Kav. 5, Jakarta", 12),
        ]
        for u in demo_users:
            cur.execute("SELECT id FROM users WHERE email = ?", (u[1],))
            if not cur.fetchone():
                cur.execute(
                    "INSERT INTO users (full_name, email, phone, password_hash, role, address, loyalty_points) VALUES (?, ?, ?, ?, ?, ?, ?)",
                    u,
                )

        cur.execute("SELECT COUNT(*) FROM orders")
        if cur.fetchone()[0] == 0:
            cur.execute("SELECT id FROM users WHERE email = 'maya@laundryapp.id'")
            maya_id = cur.fetchone()[0]
            cur.execute("SELECT id FROM users WHERE email = 'budi@laundryapp.id'")
            budi_id = cur.fetchone()[0]
            cur.execute("SELECT id FROM users WHERE email = 'kasir@laundryapp.id'")
            kasir_id = cur.fetchone()[0]

            cur.execute(
                """INSERT INTO orders (
                    order_code, user_id, created_by_staff_id, source, customer_name, customer_phone,
                    pickup_address, delivery_type, special_notes, current_status, estimated_total,
                    actual_total, delivery_fee, payment_status, weighed_at
                ) VALUES (
                    'LND-2026-1001', ?, ?, 'web', 'Maya Lin', '081234567890',
                    'Jl. Kemang Raya No. 18, Jakarta', 'pickup_delivery',
                    'Pisahkan baju putih, jangan pakai pewangi menyengat',
                    'dicuci', 55000.0, 53000.0, 5000.0, 'lunas', CURRENT_TIMESTAMP
                )""",
                (maya_id, kasir_id),
            )
            o1_id = cur.lastrowid
            cur.execute(
                "INSERT INTO order_items (order_id, service_id, estimated_qty, actual_qty, unit_price, subtotal) VALUES (?, 2, 5.0, 4.8, 10000.0, 48000.0)",
                (o1_id,),
            )
            cur.execute(
                "INSERT INTO order_status_logs (order_id, status, note, changed_by) VALUES (?, 'menunggu_jemput', 'Pesanan dibuat oleh pelanggan.', ?), (?, 'dicuci', 'Penimbangan aktual 4.8 kg selesai, masuk proses cuci.', ?)",
                (o1_id, maya_id, o1_id, kasir_id),
            )
            cur.execute(
                "INSERT INTO payments (order_id, method, amount, status, verified_by, verified_at) VALUES (?, 'qris_ewallet', 53000.0, 'verified', ?, CURRENT_TIMESTAMP)",
                (o1_id, kasir_id),
            )
            cur.execute(
                "INSERT INTO notifications (user_id, order_id, channel, title, message, sent_status) VALUES (?, ?, 'in_app', 'Berat Aktual #LND-2026-1001 Diperbarui', '4.8 kg terverifikasi oleh kasir (Rp 53.000).', 'sent')",
                (maya_id, o1_id),
            )

            cur.execute(
                """INSERT INTO orders (
                    order_code, user_id, created_by_staff_id, source, customer_name, customer_phone,
                    pickup_address, delivery_type, current_status, estimated_total,
                    actual_total, delivery_fee, payment_status, weighed_at
                ) VALUES (
                    'LND-2026-1002', ?, ?, 'web', 'Budi Santoso', '081298765432',
                    'Jl. Sudirman Kav. 5, Jakarta', 'pickup_delivery',
                    'siap_diantar_diambil', 70000.0, 70000.0, 5000.0, 'belum_bayar', CURRENT_TIMESTAMP
                )""",
                (budi_id, kasir_id),
            )
            o2_id = cur.lastrowid
            cur.execute(
                "INSERT INTO order_items (order_id, service_id, estimated_qty, actual_qty, unit_price, subtotal) VALUES (?, 3, 1.0, 1.0, 35000.0, 35000.0), (?, 4, 1.0, 1.0, 30000.0, 30000.0)",
                (o2_id, o2_id),
            )
            cur.execute(
                "INSERT INTO order_status_logs (order_id, status, note, changed_by) VALUES (?, 'menunggu_jemput', 'Pesanan diterima.', ?), (?, 'dicuci', 'Perawatan dry clean & shoe spa dimulai.', ?), (?, 'siap_diantar_diambil', 'Cucian & sepatu sudah selesai dan siap diantar.', ?)",
                (o2_id, budi_id, o2_id, kasir_id, o2_id, kasir_id),
            )
            cur.execute(
                "INSERT INTO notifications (user_id, order_id, channel, title, message, sent_status) VALUES (?, ?, 'in_app', 'Cucian #LND-2026-1002 Sudah Siap!', 'Laundry Anda siap diantar atau diambil.', 'sent')",
                (budi_id, o2_id),
            )

        conn.commit()
    finally:
        conn.close()
