-- LaundryApp (Pressly) Database Schema
-- MySQL / MariaDB (utf8mb4)

CREATE DATABASE IF NOT EXISTS pressly_laundry_db
  CHARACTER SET utf8mb4
  COLLATE utf8mb4_unicode_ci;

USE pressly_laundry_db;

-- 1. Pengguna (Pelanggan, Kasir, Admin)
CREATE TABLE IF NOT EXISTS users (
    id INT AUTO_INCREMENT PRIMARY KEY,
    full_name VARCHAR(120) NOT NULL,
    email VARCHAR(150) UNIQUE NULL,
    phone VARCHAR(30) NOT NULL,
    password_hash VARCHAR(255) NULL,
    role ENUM('customer', 'cashier', 'admin') NOT NULL DEFAULT 'customer',
    address TEXT NULL,
    loyalty_points INT NOT NULL DEFAULT 0,
    is_active TINYINT(1) NOT NULL DEFAULT 1,
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP,
    INDEX idx_users_phone (phone),
    INDEX idx_users_role (role)
);

-- 2. Katalog Layanan & Paket Promo
CREATE TABLE IF NOT EXISTS services (
    id INT AUTO_INCREMENT PRIMARY KEY,
    name VARCHAR(120) NOT NULL,
    category ENUM('kiloan', 'satuan', 'promo') NOT NULL DEFAULT 'kiloan',
    unit_type ENUM('kg', 'item', 'package') NOT NULL DEFAULT 'kg',
    price DECIMAL(12, 2) NOT NULL,
    discount_percent DECIMAL(5, 2) NOT NULL DEFAULT 0.00,
    estimated_hours INT NOT NULL DEFAULT 48,
    description TEXT NULL,
    image_url VARCHAR(255) NULL,
    is_active TINYINT(1) NOT NULL DEFAULT 1,
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP
);

-- 3. Pesanan / Transaksi Laundry
CREATE TABLE IF NOT EXISTS orders (
    id INT AUTO_INCREMENT PRIMARY KEY,
    order_code VARCHAR(32) NOT NULL UNIQUE,
    user_id INT NULL,
    created_by_staff_id INT NULL,
    source ENUM('web', 'walk_in', 'guest') NOT NULL DEFAULT 'web',
    customer_name VARCHAR(120) NOT NULL,
    customer_phone VARCHAR(30) NOT NULL,
    pickup_address TEXT NULL,
    delivery_type ENUM('pickup_delivery', 'drop_off_pickup', 'delivery_only') NOT NULL DEFAULT 'pickup_delivery',
    pickup_schedule DATETIME NULL,
    special_notes TEXT NULL,
    current_status ENUM(
        'menunggu_jemput',
        'dicuci',
        'disetrika',
        'siap_diantar_diambil',
        'selesai',
        'dibatalkan'
    ) NOT NULL DEFAULT 'menunggu_jemput',
    estimated_total DECIMAL(12, 2) NOT NULL DEFAULT 0.00,
    actual_total DECIMAL(12, 2) NOT NULL DEFAULT 0.00,
    delivery_fee DECIMAL(12, 2) NOT NULL DEFAULT 0.00,
    payment_status ENUM('belum_bayar', 'menunggu_verifikasi', 'lunas') NOT NULL DEFAULT 'belum_bayar',
    weighed_at DATETIME NULL,
    completed_at DATETIME NULL,
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP,
    CONSTRAINT fk_orders_user FOREIGN KEY (user_id) REFERENCES users(id) ON DELETE SET NULL,
    CONSTRAINT fk_orders_staff FOREIGN KEY (created_by_staff_id) REFERENCES users(id) ON DELETE SET NULL,
    INDEX idx_orders_status (current_status),
    INDEX idx_orders_phone (customer_phone),
    INDEX idx_orders_created_at (created_at)
);

-- 4. Detail Item Layanan per Pesanan
CREATE TABLE IF NOT EXISTS order_items (
    id INT AUTO_INCREMENT PRIMARY KEY,
    order_id INT NOT NULL,
    service_id INT NOT NULL,
    estimated_qty DECIMAL(8, 2) NOT NULL DEFAULT 1.00,
    actual_qty DECIMAL(8, 2) NULL,
    unit_price DECIMAL(12, 2) NOT NULL,
    subtotal DECIMAL(12, 2) NOT NULL DEFAULT 0.00,
    item_notes VARCHAR(255) NULL,
    CONSTRAINT fk_items_order FOREIGN KEY (order_id) REFERENCES orders(id) ON DELETE CASCADE,
    CONSTRAINT fk_items_service FOREIGN KEY (service_id) REFERENCES services(id) ON DELETE RESTRICT
);

-- 5. Log Riwayat Status Tracking
CREATE TABLE IF NOT EXISTS order_status_logs (
    id INT AUTO_INCREMENT PRIMARY KEY,
    order_id INT NOT NULL,
    status ENUM(
        'menunggu_jemput',
        'dicuci',
        'disetrika',
        'siap_diantar_diambil',
        'selesai',
        'dibatalkan'
    ) NOT NULL,
    note VARCHAR(255) NULL,
    changed_by INT NULL,
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    CONSTRAINT fk_logs_order FOREIGN KEY (order_id) REFERENCES orders(id) ON DELETE CASCADE,
    CONSTRAINT fk_logs_user FOREIGN KEY (changed_by) REFERENCES users(id) ON DELETE SET NULL
);

-- 6. Pembayaran & Bukti Transfer
CREATE TABLE IF NOT EXISTS payments (
    id INT AUTO_INCREMENT PRIMARY KEY,
    order_id INT NOT NULL,
    method ENUM('transfer_bank', 'qris_ewallet', 'cod') NOT NULL,
    amount DECIMAL(12, 2) NOT NULL,
    proof_url VARCHAR(255) NULL,
    notes VARCHAR(255) NULL,
    status ENUM('pending', 'verified', 'rejected') NOT NULL DEFAULT 'pending',
    verified_by INT NULL,
    verified_at DATETIME NULL,
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    CONSTRAINT fk_payments_order FOREIGN KEY (order_id) REFERENCES orders(id) ON DELETE CASCADE,
    CONSTRAINT fk_payments_verifier FOREIGN KEY (verified_by) REFERENCES users(id) ON DELETE SET NULL
);

-- 7. Notifikasi (In-App, WhatsApp, Email)
CREATE TABLE IF NOT EXISTS notifications (
    id INT AUTO_INCREMENT PRIMARY KEY,
    user_id INT NULL,
    order_id INT NULL,
    channel ENUM('in_app', 'whatsapp', 'email') NOT NULL DEFAULT 'in_app',
    title VARCHAR(150) NOT NULL,
    message TEXT NOT NULL,
    is_read TINYINT(1) NOT NULL DEFAULT 0,
    sent_status ENUM('pending', 'sent', 'failed') NOT NULL DEFAULT 'pending',
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    CONSTRAINT fk_notif_user FOREIGN KEY (user_id) REFERENCES users(id) ON DELETE SET NULL,
    CONSTRAINT fk_notif_order FOREIGN KEY (order_id) REFERENCES orders(id) ON DELETE CASCADE,
    INDEX idx_notif_user_read (user_id, is_read)
);
