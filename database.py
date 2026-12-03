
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
    ca_path = _baca_konfigurasi("ssl_ca")

    if password is None:
        raise RuntimeError("BELUM_DISIAPKAN")

    if not ca_path or not os.path.isfile(ca_path):
        raise RuntimeError("SERTIFIKAT_CA_TIDAK_DITEMUKAN")

    return mysql.connector.connect(
        host=_baca_konfigurasi("host"),
        port=int(_baca_konfigurasi("port", 4000)),
        user=_baca_konfigurasi("user"),
        password=password,
        database=_baca_konfigurasi(
            "database", "umkm_sate_pak_bowo"
        ),
        ssl_ca=ca_path,
        ssl_verify_cert=True,
        connection_timeout=15,
    )


def pesan_ramah(error):
    kode = getattr(error, "errno", None)

    if str(error) == "BELUM_DISIAPKAN":
        return (
            "Aplikasi belum disiapkan",
            "Periksa konfigurasi password MySQL pada aplikasi."
        )

    if str(error) == "SERTIFIKAT_CA_TIDAK_DITEMUKAN":
        return (
            "Sertifikat keamanan tidak ditemukan",
            "Periksa lokasi file sertifikat CA TiDB Cloud."
        )

    if kode == 2003:
        return (
            "Database tidak dapat dijangkau",
            "Periksa host, port, dan koneksi internet."
        )

    if kode == 1045:
        return (
            "Autentikasi database gagal",
            "Periksa kembali username dan password."
        )

    if kode == 1049:
        return (
            "Database belum ditemukan",
            "Pastikan database umkm_sate_pak_bowo tersedia."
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
