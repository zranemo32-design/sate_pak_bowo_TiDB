-- Migrasi SEKALI untuk database yang SUDAH ADA (umkm_sate_pak_bowo).
-- Cara paling mudah: python siapkan_database.py (otomatis, aman diulang).
-- Bila memakai MySQL Workbench, jalankan per bagian. Bagian yang sudah pernah dijalankan
-- akan menampilkan error "Duplicate ..." (aman diabaikan, tidak ada data yang berubah).
USE umkm_sate_pak_bowo;

-- (v8) Mencegah Order ID ganda. Langkah 1: hasil harus KOSONG.
SELECT order_id, COUNT(*) AS jumlah FROM penjualan GROUP BY order_id HAVING COUNT(*) > 1;
ALTER TABLE penjualan ADD UNIQUE KEY uq_penjualan_order_id (order_id);

-- (v9) Kelipatan pembelian bahan (rekomendasi beli dibulatkan ke kelipatan ini).
ALTER TABLE bahan_baku ADD COLUMN KELIPATAN_BELI DECIMAL(12,2) NOT NULL DEFAULT 1.00 AFTER HARGA_PER_SATUAN;
-- Nilai awal dari prototipe Excel (ubah sesuai kebiasaan belanja):
UPDATE bahan_baku SET KELIPATAN_BELI = 100 WHERE NAMA_BAHAN = 'Tusuk Sate';
UPDATE bahan_baku SET KELIPATAN_BELI = 10  WHERE NAMA_BAHAN = 'Lontong';

-- (v9) Mempercepat pembacaan penjualan per tanggal.
ALTER TABLE penjualan ADD KEY idx_penjualan_tanggal (tanggal);
