# Update website Sate Pak Bowo

## Fitur yang digabungkan
- Navigasi sidebar untuk Home, Input Penjualan, Transaksi Persediaan, Data Penjualan, Stok Persediaan, dan Perencanaan.
- Halaman Perencanaan membaca data transaksi dari tabel `penjualan` dan stok dari tabel `bahan_baku` yang sudah digunakan aplikasi.
- Forecast penjualan satu hari ke depan menggunakan Weighted Moving Average (WMA) dari data penjualan harian. Metode bisa dipilih: 3 hari terakhir (sama dengan Excel/Power BI, bobot 50/30/20) atau seluruh periode historis.
- Perencanaan bisa untuk 1, 7, 14, atau 30 hari ke depan; rekomendasi beli dibulatkan ke kelipatan pembelian (tabel `bahan_baku.KELIPATAN_BELI`) dan dilengkapi estimasi biaya (`HARGA_PER_SATUAN`).
- Target produksi dapat ditambah buffer persentase.
- Perhitungan kebutuhan bahan baku memakai kebutuhan per porsi yang dimasukkan pengguna, lalu dibandingkan dengan stok saat ini.
- Hasil perhitungan dapat diunduh sebagai CSV.

## Cara menjalankan

### Cara mudah (disarankan, termasuk untuk pemilik)
Prasyarat yang dipasang sekali: **Python 3.10+** (centang "Add python.exe to PATH") dan **MySQL Community Server**
(pilih *Server only*, port 3306, buat password root, biarkan MySQL berjalan sebagai Windows Service agar menyala otomatis).
Aplikasi ini memakai MySQL biasa, bukan XAMPP.
1. Ekstrak ZIP ke folder tetap, mis. `C:\SatePakBowo`.
2. Klik dua kali **JALANKAN.bat** (macOS/Linux: `JALANKAN.command`). Pada pemakaian pertama otomatis: memasang pustaka,
   menanyakan password MySQL, membuat database `umkm_sate_pak_bowo` beserta tabel dan data awal (salinan database yang ada), menyimpan
   password ke `.streamlit/secrets.toml`, lalu membuka aplikasi di browser.
3. Seterusnya cukup klik dua kali **JALANKAN.bat**. Panduan harian untuk pemilik: `PANDUAN_PEMILIK.md`.

### Cara manual (untuk pengembang)
1. Ekstrak ZIP.
2. Buka terminal pada folder `Capstone_Sate`.
3. Instal dependensi:
   `python -m pip install -r requirements.txt`
4. Pastikan MySQL aktif, lalu siapkan database: `python siapkan_database.py` (membuat database, tabel, dan mengisi data awal
   via `setup_database.sql`; aman dijalankan ulang karena tidak menghapus data dan hanya mengisi tabel yang masih kosong).
   Alternatif: impor `setup_database.sql` sekali lewat MySQL Workbench. Pastikan database `umkm_sate_pak_bowo` serta tabel
   `penjualan` dan `bahan_baku` tersedia.
5. Konfigurasi koneksi dibaca dari `.streamlit/secrets.toml` (dibuat otomatis oleh langkah 4; contoh di
   `.streamlit/secrets.toml.example`) atau variabel lingkungan `MYSQL_PASSWORD` dst. File ini jangan di-upload ke GitHub/grup;
   sudah masuk `.gitignore`.
6. Jalankan:
   `streamlit run app.py`

## Catatan penting
- Halaman Perencanaan mengasumsikan tabel `penjualan` memiliki kolom `TANGGAL`, `JUMLAH_PORSI`, `HARGA_PER_PORSI`, dan `METODE_PENJUALAN`; tabel `bahan_baku` memiliki kolom `ID_BAHAN`, `NAMA_BAHAN`, `KATEGORI`, `STOK_SAAT_INI`, `SATUAN`, dan `STOK_MINIMUM`.
- Kebutuhan bahan per porsi belum diambil dari tabel resep karena tabel resep/BOM belum ada pada struktur kode yang diberikan. Pengguna memasukkan takaran per porsi di halaman Perencanaan (tersimpan di resep.json). Pastikan satuan takaran sama dengan satuan stok (misalnya kg dengan kg, bukan gram dengan kg).
- WMA default memakai 3 hari terakhir yang ada transaksi, bobot [terbaru, 0,6x sisa, 0,4x sisa] (50/30/20 bila bobot terbaru 50%). Pilihan "Seluruh periode historis" memakai semua hari pada periode (7/14/30) dengan bobot menurun linear. Buffer bawaan 5% (sama dengan Excel).
- Takaran per porsi disimpan ke `resep.json` (klik Simpan Takaran) dan dimuat otomatis. Tabel hasil selalu dihitung ulang saat parameter berubah.
- Hari tanpa transaksi, secara bawaan, TIDAK dihitung (opsi "Abaikan hari tanpa transaksi" aktif) sehingga perkiraan tidak turun karena hari libur/belum dicatat. Matikan opsi ini bila hari kosong memang berarti tidak laku. Toko yang buka hari Minggu tetap terhitung normal (tidak ada anggapan Minggu libur).
- Uji kembali fitur terhadap database lokal sebelum digunakan operasional. Saya hanya dapat memvalidasi sintaks kode di lingkungan ini, bukan koneksi ke MySQL lokal milik pengguna.

## Checklist sebelum serah terima ke pemilik
- [ ] Cocokkan takaran per porsi di menu Perencanaan Bahan Baku (nilai awal dari prototipe Excel; bahan tanpa nilai awal, mis. arang, perlu diisi), lalu klik Simpan Takaran (tersimpan di `resep.json`, ikut diserahkan).
- [ ] Hapus data uji atau ganti data awal dengan data asli pemilik.
- [ ] Coba catat 1 penjualan dan 1 transaksi persediaan, lalu cek hasilnya di Data Penjualan dan Stok Persediaan.
- [ ] Buat shortcut JALANKAN.bat di Desktop pemilik dan tunjukkan tombol cadangan data (Data Penjualan > Simpan ke CSV).
- Metode penjualan di form dan di database sudah sama (`Offline`, `GrabFood`, `GoFood`).

## Untuk database yang SUDAH berjalan (wajib sekali, versi v9)
Jalankan sekali: `python siapkan_database.py` (masukkan password MySQL). Skrip tidak menghapus atau mengubah data; ia hanya
memasang aturan UNIQUE pada `penjualan.order_id` (v8), menambah kolom `bahan_baku.KELIPATAN_BELI` (v9; nilai awal tusuk sate 100,
lontong 10, lainnya 1; nilai yang kamu ubah sendiri tidak akan ditimpa) dan indeks tanggal penjualan. Aman dijalankan berulang.
Alternatif: jalankan `migrasi_database.sql` di MySQL Workbench. Bila belum dimigrasi, halaman Perencanaan tetap jalan dengan
kelipatan 1.

Ubah kelipatan beli sesuai kebiasaan belanja, misalnya:
`UPDATE bahan_baku SET KELIPATAN_BELI = 0.5 WHERE NAMA_BAHAN = 'Daging Ayam';`
