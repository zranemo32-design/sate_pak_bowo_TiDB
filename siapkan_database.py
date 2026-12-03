"""Penyiapan database Sate Pak Bowo (cukup dijalankan SEKALI).

Dipanggil otomatis oleh JALANKAN.bat bila belum ada .streamlit/secrets.toml.
Aman dijalankan ulang: tidak pernah menghapus data; data awal hanya diisi
bila tabelnya masih kosong.
"""
import getpass
import json
import os
import re
import sys

import mysql.connector
from mysql.connector import Error

BASE = os.path.dirname(os.path.abspath(__file__))
SECRETS = os.path.join(BASE, ".streamlit", "secrets.toml")
SQL_FILE = os.path.join(BASE, "setup_database.sql")


def tanya(label, bawaan):
    jawab = input(f"{label} [tekan Enter untuk '{bawaan}']: ").strip()
    return jawab or bawaan


def coba_masuk(host, port, user, password):
    return mysql.connector.connect(host=host, port=port, user=user,
                                   password=password, connection_timeout=5)


def minta_akses():
    print("\nMasukkan password MySQL yang dibuat saat MySQL dipasang.")
    print("(Saat mengetik password, huruf TIDAK akan terlihat di layar. Itu normal. Tekan Enter setelah selesai.)\n")
    host, port, user = "localhost", 3306, "root"
    for percobaan in range(1, 4):
        password = getpass.getpass("Password MySQL: ")
        try:
            conn = coba_masuk(host, port, user, password)
            return conn, host, port, user, password
        except Error as e:
            if e.errno == 1045:
                print(f"  Password salah. Coba lagi ({percobaan}/3).")
            elif e.errno == 2003:
                print("\n  MySQL belum menyala atau belum terpasang.")
                print("  Nyalakan dulu: tekan tombol Windows, ketik 'Services', cari yang namanya")
                print("  diawali 'MySQL', klik kanan lalu Start. Setelah itu jalankan JALANKAN lagi.")
                return None
            else:
                print(f"  Gagal terhubung: {e}")
    return None


def tulis_secrets(host, port, user, password, database):
    os.makedirs(os.path.dirname(SECRETS), exist_ok=True)
    isi = (
        "[mysql]\n"
        f"host = {json.dumps(host)}\n"
        f"port = {port}\n"
        f"user = {json.dumps(user)}\n"
        f"password = {json.dumps(password)}\n"
        f"database = {json.dumps(database)}\n"
    )
    with open(SECRETS, "w", encoding="utf-8") as f:
        f.write(isi)


def baca_pernyataan_sql():
    with open(SQL_FILE, encoding="utf-8") as f:
        teks = f.read()
    teks = "\n".join(b for b in teks.splitlines() if not b.lstrip().startswith("--"))
    return [p.strip() for p in re.split(r";\s*(?:\n|$)", teks) if p.strip()]


def siapkan(conn):
    cur = conn.cursor()
    jumlah_awal = {}
    for stmt in baca_pernyataan_sql():
        kepala = stmt.split(None, 4)
        perintah = " ".join(kepala[:3]).upper()
        if perintah.startswith("INSERT INTO"):
            tabel = kepala[2].lower()
            if tabel not in jumlah_awal:
                cur.execute(f"SELECT COUNT(*) FROM {tabel}")
                jumlah_awal[tabel] = cur.fetchone()[0]
            if jumlah_awal[tabel] > 0:
                continue  # tabel sudah berisi: jangan ditimpa / digandakan
        cur.execute(stmt)
    conn.commit()
    cur.close()


def migrasi(conn, nama_db):
    """Untuk database lama: pasang aturan UNIQUE pada order_id (v8) serta kolom
    KELIPATAN_BELI dan indeks tanggal (v9). Aman diulang; data tidak pernah dihapus."""
    cur = conn.cursor()
    try:
        cur.execute(f"SELECT order_id FROM {nama_db}.penjualan GROUP BY order_id HAVING COUNT(*) > 1")
        ganda = [r[0] for r in cur.fetchall()]
        if ganda:
            print(f"\nPERHATIAN: ada Order ID ganda: {', '.join(ganda)}.")
            print("Perbaiki/hapus yang ganda lewat menu Data Penjualan, lalu jalankan siapkan_database.py lagi.")
        else:
            try:
                cur.execute(f"ALTER TABLE {nama_db}.penjualan ADD UNIQUE KEY uq_penjualan_order_id (order_id)")
                conn.commit()
                print("Aturan anti-Order-ID-ganda berhasil dipasang.")
            except Error as e:
                if e.errno != 1061:  # 1061 = sudah terpasang, tidak masalah
                    raise

        # v9: kolom kelipatan pembelian. Nilai awal hanya diisi saat kolom BARU dibuat,
        # sehingga perubahan manual pengguna tidak tertimpa pada pemakaian berikutnya.
        try:
            cur.execute(f"ALTER TABLE {nama_db}.bahan_baku "
                        "ADD COLUMN KELIPATAN_BELI DECIMAL(12,2) NOT NULL DEFAULT 1.00 AFTER HARGA_PER_SATUAN")
            cur.execute(f"UPDATE {nama_db}.bahan_baku SET KELIPATAN_BELI = 100 WHERE NAMA_BAHAN = 'Tusuk Sate'")
            cur.execute(f"UPDATE {nama_db}.bahan_baku SET KELIPATAN_BELI = 10 WHERE NAMA_BAHAN = 'Lontong'")
            conn.commit()
            print("Kolom kelipatan pembelian bahan berhasil ditambahkan.")
        except Error as e:
            if e.errno != 1060:  # 1060 = kolom sudah ada, tidak masalah
                raise

        # v9: indeks tanggal penjualan (mempercepat peramalan).
        try:
            cur.execute(f"ALTER TABLE {nama_db}.penjualan ADD KEY idx_penjualan_tanggal (tanggal)")
            conn.commit()
        except Error as e:
            if e.errno != 1061:
                raise
    finally:
        cur.close()


def main():
    print("=" * 60)
    print("  PENYIAPAN DATABASE SATE PAK BOWO")
    print("=" * 60)
    akses = minta_akses()
    if akses is None:
        print("\nPenyiapan dihentikan.")
        return 1
    conn, host, port, user, password = akses
    nama_db = "umkm_sate_pak_bowo"
    try:
        siapkan(conn)
        migrasi(conn, nama_db)
        cur = conn.cursor()
        cur.execute(f"SELECT COUNT(*) FROM {nama_db}.penjualan")
        n_jual = cur.fetchone()[0]
        cur.execute(f"SELECT COUNT(*) FROM {nama_db}.bahan_baku")
        n_bahan = cur.fetchone()[0]
        cur.close()
    except Error as e:
        print(f"\nGagal menyiapkan database: {e}")
        return 1
    finally:
        conn.close()
    tulis_secrets(host, port, user, password, nama_db)
    print(f"\nSelesai. Database siap: {n_jual} transaksi penjualan dan {n_bahan} bahan baku.")
    print("Password disimpan di komputer ini saja (.streamlit/secrets.toml), jangan dikirim ke orang lain.")
    return 0


if __name__ == "__main__":
    sys.exit(main())
