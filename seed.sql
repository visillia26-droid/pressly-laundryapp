-- Seed awal layanan LaundryApp (Pressly)
USE pressly_laundry_db;

INSERT INTO services (name, category, unit_type, price, discount_percent, estimated_hours, description, image_url) VALUES
('Cuci Kering Lipat', 'kiloan', 'kg', 7000.00, 0.00, 24, 'Cuci bersih dengan deterjen hipoalergenik, pengeringan mesin, dan lipat rapi per kategori.', 'images/stitch/image_2.png'),
('Cuci Setrika Uap', 'kiloan', 'kg', 10000.00, 0.00, 24, 'Cuci menyeluruh dipadukan setrika uap presisi agar pakaian kerja & linen bebas kusut.', 'images/stitch/image_3.png'),
('Dry Clean Jas / Blazer', 'satuan', 'item', 35000.00, 0.00, 48, 'Perawatan khusus bahan sensitif, jas, gaun, dan wol tanpa merusak serat kain.', 'images/stitch/image_4.png'),
('Cuci Sepatu Sneakers Spa', 'satuan', 'item', 30000.00, 0.00, 48, 'Pembersihan menyeluruh upper, midsole whitening, tali sepatu, dan UV ozone deodorizing.', 'images/stitch/image_5.png'),
('Cuci Karpet & Permadani', 'satuan', 'item', 25000.00, 0.00, 72, 'Ekstraksi debu mendalam, pencucian higienis, dan pengeringan anti-bau apek.', NULL),
('Paket Express 6 Jam', 'promo', 'kg', 15000.00, 10.00, 6, 'Layanan prioritas selesai di hari yang sama (cuci, kering, setrika, lipat rapi).', NULL),
('Paket Keluarga Hemat 10 Kg', 'promo', 'package', 85000.00, 15.00, 48, 'Bundling cuci setrika hingga 10 kg untuk kebutuhan mingguan keluarga dengan harga hemat.', 'images/stitch/image_1.png');
