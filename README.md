# Pressly — LaundryApp Full-Stack Web Application

Aplikasi web platform layanan laundry full-stack menggunakan **Python (Flask)** dengan arsitektur MVC/Layered (`controllers`, `services`, `repositories`, `db`), **Jinja2 templates**, **Tailwind CSS + custom tactile motion**, dan **MySQL / MariaDB** via `PyMySQL` (parameterized queries).

## Fitur Utama

### Pelanggan & Tamu (Guest)
- **Katalog Layanan & Harga**: Cuci Kering Lipat, Cuci Setrika Uap, Dry Clean, Cuci Sepatu, Cuci Karpet, dan Paket Promo.
- **Pemesanan Online & Guest Checkout**: Pesan tanpa login wajib, pilih banyak layanan, catatan perawatan khusus, jadwal jemput, dan kalkulasi subtotal otomatis.
- **Pelacakan Real-Time**: Cari kode transaksi (contoh: `LND-2026-1001`) dengan timeline animasi 5 tahap (`Menunggu Jemput -> Dicuci -> Disetrika -> Siap Diantar/Diambil -> Selesai`).
- **Pembayaran & Bukti Transfer**: Lihat estimasi awal vs total final setelah penimbangan, pilih Transfer Bank / QRIS / COD, dan unggah bukti transfer dengan pratinjau gambar.
- **Riwayat & Struk Digital**: Lihat riwayat transaksi dan cetak/simpan struk digital.
- **Pusat Notifikasi**: Notifikasi In-App + hook adapter WhatsApp & Email saat cucian selesai.

### Admin & Kasir
- **Manajemen Pesanan & Walk-In**: Catat pesanan walk-in, input berat/jumlah aktual dengan transaksi SQL atomik.
- **Update Status**: Perbarui status pesanan dan catat ke `order_status_logs` + kirim notifikasi otomatis.
- **CRUD Layanan & Promo**: Kelola layanan, kategori, harga, diskon, dan estimasi jam.
- **Database Pelanggan**: Direktori pelanggan dengan pencarian, jumlah order, dan poin loyalitas.
- **Cetak Struk Thermal**: Format struk 58mm/80mm siap cetak.
- **Laporan Keuangan**: Ringkasan omzet harian, mingguan, bulanan, breakdown status pembayaran, dan layanan terlaris dengan grafik Chart.js.

## Cara Menjalankan

1. **Pastikan MySQL / MariaDB berjalan** (misalnya melalui XAMPP atau Laragon).
2. **Aktifkan virtual environment & install dependencies**:
   ```powershell
   python -m venv .venv
   .\.venv\Scripts\Activate.ps1
   pip install -r requirements.txt
   ```
3. **Konfigurasi `.env`**:
   Salin `.env.example` menjadi `.env` dan sesuaikan `DB_HOST`, `DB_USER`, `DB_PASSWORD`, `DB_NAME`.
4. **Inisialisasi Database & Data Awal**:
   ```powershell
   python init_db.py
   ```
5. **Jalankan Server Flask**:
   ```powershell
   python run.py
   ```
   Buka `http://127.0.0.1:5000` di browser.

## Akun Demo
- **Admin**: `admin@laundryapp.id` / `admin123`
- **Kasir**: `kasir@laundryapp.id` / `kasir123`
- **Pelanggan**: `maya@laundryapp.id` / `customer123`
