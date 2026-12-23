import os
import pymysql
from dotenv import load_dotenv
from werkzeug.security import generate_password_hash

load_dotenv()

DB_HOST = os.getenv("DB_HOST", "127.0.0.1")
DB_PORT = int(os.getenv("DB_PORT", "3306"))
DB_USER = os.getenv("DB_USER", "root")
DB_PASSWORD = os.getenv("DB_PASSWORD", "")
DB_NAME = os.getenv("DB_NAME", "pressly_laundry_db")


def run_sql_file(cursor, path):
    with open(path, "r", encoding="utf-8") as f:
        sql = f.read()
    for statement in [s.strip() for s in sql.split(";") if s.strip()]:
        cursor.execute(statement)


def main():
    conn = pymysql.connect(
        host=DB_HOST,
        port=DB_PORT,
        user=DB_USER,
        password=DB_PASSWORD,
        charset="utf8mb4",
        autocommit=True,
    )
    try:
        with conn.cursor() as cur:
            print("Applying schema.sql...")
            run_sql_file(cur, "schema.sql")

            cur.execute(f"USE {DB_NAME}")
            cur.execute("SELECT COUNT(*) FROM services")
            if cur.fetchone()[0] == 0:
                print("Applying seed.sql...")
                run_sql_file(cur, "seed.sql")

            # Seed demo users individually if missing
            demo_users = [
                ("Admin Pressly", "admin@laundryapp.id", "081200000001", generate_password_hash("admin123"), "admin", "Outlet Pusat Pressly", 0),
                ("Kasir Utama", "kasir@laundryapp.id", "081200000002", generate_password_hash("kasir123"), "cashier", "Outlet Pusat Pressly", 0),
                ("Maya Lin", "maya@laundryapp.id", "081234567890", generate_password_hash("customer123"), "customer", "Jl. Kemang Raya No. 18, Jakarta", 25),
                ("Budi Santoso", "budi@laundryapp.id", "081298765432", generate_password_hash("customer123"), "customer", "Jl. Sudirman Kav. 5, Jakarta", 12),
            ]
            for u in demo_users:
                cur.execute("SELECT id FROM users WHERE email = %s", (u[1],))
                if not cur.fetchone():
                    print(f"Seeding user {u[1]}...")
                    cur.execute(
                        "INSERT INTO users (full_name, email, phone, password_hash, role, address, loyalty_points) VALUES (%s, %s, %s, %s, %s, %s, %s)",
                        u,
                    )

            # Seed sample orders if empty
            cur.execute("SELECT COUNT(*) FROM orders")
            if cur.fetchone()[0] == 0:
                print("Seeding sample orders...")
                cur.execute("SELECT id FROM users WHERE email = 'maya@laundryapp.id'")
                maya_id = cur.fetchone()[0]
                cur.execute("SELECT id FROM users WHERE email = 'budi@laundryapp.id'")
                budi_id = cur.fetchone()[0]
                cur.execute("SELECT id FROM users WHERE email = 'kasir@laundryapp.id'")
                kasir_id = cur.fetchone()[0]

                # Order 1: In washing
                cur.execute(
                    """
                    INSERT INTO orders (
                        order_code, user_id, created_by_staff_id, source, customer_name, customer_phone,
                        pickup_address, delivery_type, special_notes, current_status, estimated_total,
                        actual_total, delivery_fee, payment_status, weighed_at
                    ) VALUES (
                        'LND-2026-1001', %s, %s, 'web', 'Maya Lin', '081234567890',
                        'Jl. Kemang Raya No. 18, Jakarta', 'pickup_delivery', 'Pisahkan baju putih, jangan pakai pewangi menyengat',
                        'dicuci', 55000.00, 53000.00, 5000.00, 'lunas', NOW()
                    )
                    """,
                    (maya_id, kasir_id),
                )
                o1_id = cur.lastrowid
                cur.execute(
                    "INSERT INTO order_items (order_id, service_id, estimated_qty, actual_qty, unit_price, subtotal) VALUES (%s, 2, 5.0, 4.8, 10000.00, 48000.00)",
                    (o1_id,),
                )
                cur.execute(
                    "INSERT INTO order_status_logs (order_id, status, note, changed_by) VALUES "
                    "(%s, 'menunggu_jemput', 'Pesanan dibuat oleh pelanggan.', %s),"
                    "(%s, 'dicuci', 'Penimbangan aktual 4.8 kg selesai, masuk proses cuci.', %s)",
                    (o1_id, maya_id, o1_id, kasir_id),
                )
                cur.execute(
                    "INSERT INTO payments (order_id, method, amount, status, verified_by, verified_at) VALUES (%s, 'qris_ewallet', 53000.00, 'verified', %s, NOW())",
                    (o1_id, kasir_id),
                )
                cur.execute(
                    "INSERT INTO notifications (user_id, order_id, channel, title, message, sent_status) VALUES "
                    "(%s, %s, 'in_app', 'Berat Aktual #LND-2026-1001 Diperbarui', '4.8 kg terverifikasi oleh kasir (Rp 53.000).', 'sent')",
                    (maya_id, o1_id),
                )

                # Order 2: Ready for pickup/delivery
                cur.execute(
                    """
                    INSERT INTO orders (
                        order_code, user_id, created_by_staff_id, source, customer_name, customer_phone,
                        pickup_address, delivery_type, current_status, estimated_total,
                        actual_total, delivery_fee, payment_status, weighed_at
                    ) VALUES (
                        'LND-2026-1002', %s, %s, 'web', 'Budi Santoso', '081298765432',
                        'Jl. Sudirman Kav. 5, Jakarta', 'pickup_delivery',
                        'siap_diantar_diambil', 70000.00, 70000.00, 5000.00, 'belum_bayar', NOW()
                    )
                    """,
                    (budi_id, kasir_id),
                )
                o2_id = cur.lastrowid
                cur.execute(
                    "INSERT INTO order_items (order_id, service_id, estimated_qty, actual_qty, unit_price, subtotal) VALUES "
                    "(%s, 3, 1.0, 1.0, 35000.00, 35000.00), (%s, 4, 1.0, 1.0, 30000.00, 30000.00)",
                    (o2_id, o2_id),
                )
                cur.execute(
                    "INSERT INTO order_status_logs (order_id, status, note, changed_by) VALUES "
                    "(%s, 'menunggu_jemput', 'Pesanan diterima.', %s),"
                    "(%s, 'dicuci', 'Perawatan dry clean & shoe spa dimulai.', %s),"
                    "(%s, 'siap_diantar_diambil', 'Cucian & sepatu sudah selesai dan siap diantar.', %s)",
                    (o2_id, budi_id, o2_id, kasir_id, o2_id, kasir_id),
                )
                cur.execute(
                    "INSERT INTO notifications (user_id, order_id, channel, title, message, sent_status) VALUES "
                    "(%s, %s, 'in_app', 'Cucian #LND-2026-1002 Sudah Siap!', 'Laundry Anda siap diantar atau diambil.', 'sent'),"
                    "(%s, %s, 'whatsapp', '[WA] Cucian #LND-2026-1002 Sudah Siap!', 'To 081298765432: Laundry Anda sudah siap.', 'sent')",
                    (budi_id, o2_id, budi_id, o2_id),
                )

            print("Database initialization completed successfully.")
    finally:
        conn.close()


if __name__ == "__main__":
    main()
