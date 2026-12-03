
import os
import mysql.connector


def _baca_konfigurasi(nama, bawaan=None):
    """Urutan pencarian: st.secrets -> variabel lingkungan -> nilai bawaan."""
    try:
        import streamlit as st
        if "mysql" in st.secrets and nama in st.secrets["mysql"]:
            return st.secrets["mysql"][nama]
    except Exception:
        pass

    return os.environ.get(f"MYSQL_{nama.upper()}", bawaan)


def get_connection():
    password = _baca_konfigurasi("password")

    if password is None:
        raise RuntimeError("BELUM_DISIAPKAN")

    return mysql.connector.connect(
        host=_baca_konfigurasi("host", "localhost"),
        port=int(_baca_konfigurasi("port", 3306)),
        user=_baca_konfigurasi("user", "root"),
        password=password,
        database=_baca_konfigurasi(
            "database", "umkm_sate_pak_bowo"
        ),
        connection_timeout=5,
    )


def pesan_ramah(error):
    kode = getattr(error, "errno", None)

    if str(error) == "BELUM_DISIAPKAN":
        return (
            "Aplikasi belum disiapkan",
            "Periksa konfigurasi password MySQL pada aplikasi."
        )

    if kode == 2003:
        return (
            "Database (MySQL) belum menyala",
            "Nyalakan layanan MySQL, kemudian muat ulang halaman."
        )

    if kode == 1045:
        return (
            "Password MySQL tidak cocok",
            "Periksa kembali username dan password MySQL."
        )

    if kode == 1049:
        return (
            "Database belum dibuat",
            "Pastikan database umkm_sate_pak_bowo sudah tersedia."
        )

    return (
        "Aplikasi belum bisa terhubung ke database",
        str(error)
    )


def cek_koneksi():
    try:
        conn = get_connection()
        conn.close()
        return True, None

    except Exception as e:
        return False, pesan_ramah(e)
