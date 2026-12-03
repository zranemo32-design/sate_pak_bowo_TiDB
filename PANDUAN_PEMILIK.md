# Panduan Singkat — Aplikasi Sate Pak Bowo

## Membuka aplikasi (setiap hari)
1. Pastikan komputer sudah menyala. (MySQL menyala sendiri bersama komputer.)
2. Klik dua kali file **JALANKAN** di folder ini.
3. Akan muncul jendela hitam, lalu aplikasi terbuka sendiri di browser. **Jangan tutup jendela hitam** selama aplikasi dipakai.
4. Selesai bekerja? Tutup browser, lalu tutup jendela hitam.

## Pekerjaan sehari-hari
| Mau apa? | Klik menu |
|---|---|
| Ada sate terjual | **Input Penjualan** → isi jumlah porsi → **Simpan Penjualan** |
| Habis belanja bahan, atau memakai bahan | **Transaksi Persediaan** |
| Lihat sisa bahan | **Stok Persediaan** |
| Mau belanja apa besok? | **Perencanaan Bahan Baku** (ada Ringkasan belanja yang bisa disalin ke WhatsApp) |
| Salah catat penjualan | **Data Penjualan** → buka "Salah catat?" → hapus → catat ulang |

Tips: tulisan **⚠️ hampir habis** di Beranda artinya ada bahan yang perlu dibeli.

## Rencana Belanja — isi takaran sekali saja
Di menu **Perencanaan Bahan Baku**, bagian "2. Perhitungan Kebutuhan Bahan Baku", isi berapa banyak tiap bahan untuk 1 porsi sate (misalnya daging ayam 0,1 kg), lalu **SIMPAN TAKARAN**. Setelah itu tidak perlu diisi lagi, kecuali takarannya berubah. Nilai awalnya sudah terisi dari prototipe; cocokkan dengan takaran sebenarnya, dan isi bahan yang masih kosong (misalnya arang).

## Cadangan data
Di menu **Data Penjualan** ada tombol **Simpan data ini ke file CSV/Excel (cadangan)**. Tekan sebulan sekali dan simpan filenya di tempat aman (flashdisk / Google Drive).

## Kalau ada masalah
| Yang terlihat | Yang dilakukan |
|---|---|
| "Database (MySQL) belum menyala" | Tekan tombol Windows → ketik **Services** → cari yang namanya diawali **MySQL** → klik kanan → **Start** → tekan **F5** di browser |
| "Password MySQL tidak cocok" | Hapus file `secrets.toml` di folder `.streamlit`, lalu klik dua kali **JALANKAN** dan isi password lagi |
| Browser tidak terbuka sendiri | Buka browser, ketik `localhost:8501` di kolom alamat |
| Jendela hitam tertutup sendiri | Klik dua kali **JALANKAN** lagi |
