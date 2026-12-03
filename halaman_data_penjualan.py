
import math
from decimal import Decimal, ROUND_HALF_UP
from datetime import date

import mysql.connector
import streamlit as st
import database

from database import get_connection


# ============================================================
# STANDAR PEMAKAIAN BAHAN BAKU PER 1 PORSI
# ============================================================

TAKARAN_PER_PORSI = {
    "daging ayam": Decimal("0.200"),
    "tusuk sate": Decimal("10.00"),
    "kecap": Decimal("0.020667"),
    "arang": Decimal("0.100"),
    "lontong": Decimal("0.933333"),
    "bawang putih": Decimal("0.025"),
    "bawang merah": Decimal("0.025"),
    "cabai": Decimal("0.025"),
    "bumbu kacang": Decimal("0.033333"),
}

DUA_DESIMAL = Decimal("0.01")


# ============================================================
# FUNGSI BANTU
# ============================================================

def _desimal(nilai):
    """Konversi nilai database menjadi Decimal."""
    return Decimal(str(nilai if nilai is not None else 0))


def _jumlah_pemakaian(takaran, jumlah_porsi):
    """Hitung pemakaian bahan dan bulatkan dua desimal."""
    return (
        takaran * Decimal(int(jumlah_porsi))
    ).quantize(
        DUA_DESIMAL,
        rounding=ROUND_HALF_UP
    )


# ============================================================
# HALAMAN INPUT PENJUALAN
# ============================================================

def tampilkan_halaman_penjualan():

    st.title("Input Penjualan")
    st.write("Masukkan transaksi penjualan sate.")

    # --------------------------------------------------------
    # DIAGNOSTIK KONEKSI DATABASE
    # --------------------------------------------------------

    with st.expander("Informasi Koneksi Database", expanded=True):

        try:
            host_konfigurasi = database._baca_konfigurasi("host")
            port_konfigurasi = database._baca_konfigurasi("port", 4000)

            st.write("Host konfigurasi:", host_konfigurasi)
            st.write("Port konfigurasi:", port_konfigurasi)

            conn_test = get_connection()
            cursor_test = conn_test.cursor()

            cursor_test.execute("""
                SELECT DATABASE(), @@hostname, @@port
            """)

            hasil = cursor_test.fetchone()

            st.write("Database aktual:", hasil[0])
            st.write("Hostname aktual:", hasil[1])
            st.write("Port aktual:", hasil[2])

            cursor_test.close()
            conn_test.close()

            if (
                host_konfigurasi
                != "gateway01.ap-southeast-1.prod.aws.tidbcloud.com"
            ):
                st.error(
                    "Koneksi belum mengarah ke TiDB Cloud. "
                    "Periksa konfigurasi secrets.toml."
                )
                return

            if str(port_konfigurasi) != "4000":
                st.error(
                    "Port koneksi bukan 4000. "
                    "Periksa konfigurasi secrets.toml."
                )
                return

            st.success("Konfigurasi koneksi mengarah ke TiDB Cloud.")

        except Exception as e:
            st.error(f"Gagal memeriksa koneksi database: {e}")
            return

    # --------------------------------------------------------
    # NOTIFIKASI TRANSAKSI BERHASIL
    # --------------------------------------------------------

    if "pesan_penjualan" in st.session_state:
        st.success(
            st.session_state.pop("pesan_penjualan"),
            icon="✅"
        )

    # --------------------------------------------------------
    # FORM INPUT PENJUALAN
    # --------------------------------------------------------

    with st.form("form_penjualan"):

        tanggal = st.date_input(
            "Tanggal Penjualan",
            value=date.today(),
            max_value=date.today()
        )

        produk = "Sate Ayam"

        st.text_input(
            "Produk",
            value=produk,
            disabled=True
        )

        jumlah_porsi = st.number_input(
            "Jumlah Porsi",
            min_value=1,
            step=1
        )

        harga = 25000

        st.write("Harga per Porsi: Rp25.000")

        metode_penjualan = st.selectbox(
            "Metode Penjualan",
            ["Offline", "GrabFood", "GoFood"]
        )

        simpan = st.form_submit_button(
            "Simpan Penjualan",
            type="primary",
            width="stretch"
        )

    st.caption(
        "Salah catat? Buka menu **Data Penjualan** untuk menghapus "
        "transaksi yang salah, lalu catat ulang."
    )

    if not simpan:
        return

    # --------------------------------------------------------
    # PROSES PENYIMPANAN TRANSAKSI
    # --------------------------------------------------------

    conn = None
    cursor = None
    transaksi_dimulai = False

    try:

        conn = get_connection()
        cursor = conn.cursor()

        # Mulai transaksi database.
        conn.start_transaction()
        transaksi_dimulai = True

        # Ambil dan kunci seluruh data bahan baku.
        cursor.execute("""
            SELECT
                ID_BAHAN,
                NAMA_BAHAN,
                SATUAN,
                STOK_SAAT_INI,
                HARGA_PER_SATUAN
            FROM bahan_baku
            FOR UPDATE
        """)

        baris_bahan = cursor.fetchall()

        bahan_db = {
            str(row[1]).strip().lower(): {
                "id": int(row[0]),
                "nama": str(row[1]).strip(),
                "satuan": str(row[2]).strip().lower(),
                "stok": _desimal(row[3]),
                "harga": _desimal(row[4]),
            }
            for row in baris_bahan
        }

        # ----------------------------------------------------
        # VALIDASI BAHAN BAKU DAN SATUAN
        # ----------------------------------------------------

        satuan_harapan = {
            "daging ayam": "kg",
            "tusuk sate": "buah",
            "kecap": "liter",
            "arang": "kg",
            "lontong": "buah",
            "bumbu kacang": "kg",
            "bawang putih": "kg",
            "bawang merah": "kg",
            "cabai": "kg",
        }

        bahan_hilang = [
            nama
            for nama in TAKARAN_PER_PORSI
            if nama not in bahan_db
        ]

        if bahan_hilang:
            raise RuntimeError(
                "Bahan berikut tidak ditemukan di database: "
                + ", ".join(bahan_hilang)
            )

        satuan_salah = []

        for nama, satuan in satuan_harapan.items():

            if bahan_db[nama]["satuan"] != satuan:

                satuan_salah.append(
                    f"{bahan_db[nama]['nama']} "
                    f"(database: {bahan_db[nama]['satuan']}, "
                    f"seharusnya: {satuan})"
                )

        if satuan_salah:
            raise RuntimeError(
                "Satuan bahan baku belum sesuai: "
                + "; ".join(satuan_salah)
            )

        # ----------------------------------------------------
        # HITUNG KEBUTUHAN DAN VALIDASI STOK
        # ----------------------------------------------------

        pemakaian = []
        stok_kurang = []

        for nama, takaran in TAKARAN_PER_PORSI.items():

            data = bahan_db[nama]

            jumlah_keluar = _jumlah_pemakaian(
                takaran,
                jumlah_porsi
            )

            if jumlah_keluar <= 0:
                continue

            if data["stok"] < jumlah_keluar:

                stok_kurang.append(
                    f"{data['nama']}: stok {data['stok']} "
                    f"{data['satuan']}, kebutuhan "
                    f"{jumlah_keluar} {data['satuan']}"
                )

            pemakaian.append({
                "id": data["id"],
                "nama": data["nama"],
                "jumlah": jumlah_keluar,
                "harga": data["harga"],
            })

        if stok_kurang:
            raise RuntimeError(
                "Stok tidak mencukupi. Transaksi tidak disimpan. "
                + " | ".join(stok_kurang)
            )

        # ----------------------------------------------------
        # PEMBUATAN ORDER ID OTOMATIS
        # ----------------------------------------------------

        tanggal_id = tanggal.strftime("%Y%m%d")
        pola = f"STB{tanggal_id}%"
        awal = len(f"STB{tanggal_id}") + 1

        order_id = None

        for _ in range(5):

            cursor.execute("""
                SELECT COALESCE(
                    MAX(
                        CAST(
                            SUBSTRING(ORDER_ID, %s)
                            AS UNSIGNED
                        )
                    ),
                    0
                )
                FROM penjualan
                WHERE ORDER_ID LIKE %s
            """, (awal, pola))

            urutan = int(cursor.fetchone()[0]) + 1

            calon_order_id = (
                f"STB{tanggal_id}{urutan:02d}"
            )

            try:

                cursor.execute("""
                    INSERT INTO penjualan (
                        ORDER_ID,
                        TANGGAL,
                        JUMLAH_PORSI,
                        HARGA_PER_PORSI,
                        METODE_PENJUALAN
                    )
                    VALUES (%s, %s, %s, %s, %s)
                """, (
                    calon_order_id,
                    tanggal,
                    int(jumlah_porsi),
                    harga,
                    metode_penjualan
                ))

                order_id = calon_order_id
                break

            except mysql.connector.IntegrityError as exc:

                if exc.errno != 1062:
                    raise

        if order_id is None:
            raise RuntimeError(
                "Nomor transaksi bentrok berulang kali. "
                "Silakan coba simpan lagi."
            )

        # ----------------------------------------------------
        # PENGURANGAN STOK BAHAN BAKU
        # ----------------------------------------------------

        for item in pemakaian:

            cursor.execute("""
                UPDATE bahan_baku
                SET STOK_SAAT_INI = STOK_SAAT_INI - %s
                WHERE ID_BAHAN = %s
                  AND STOK_SAAT_INI >= %s
            """, (
                item["jumlah"],
                item["id"],
                item["jumlah"]
            ))

            if cursor.rowcount != 1:
                raise RuntimeError(
                    f"Stok {item['nama']} berubah atau "
                    "tidak mencukupi. Transaksi dibatalkan."
                )

            # Catat transaksi persediaan jenis Keluar.
            cursor.execute("""
                INSERT INTO transaksi_persediaan (
                    ID_BAHAN,
                    JENIS_TRANSAKSI,
                    JUMLAH,
                    HARGA_PER_SATUAN,
                    KETERANGAN
                )
                VALUES (%s, 'Keluar', %s, %s, %s)
            """, (
                item["id"],
                item["jumlah"],
                item["harga"],
                f"Pemakaian bahan untuk penjualan {order_id}"
            ))

        # ----------------------------------------------------
        # SIMPAN SELURUH TRANSAKSI
        # ----------------------------------------------------

        conn.commit()
        transaksi_dimulai = False

        # Hitung total porsi penjualan pada tanggal tersebut.
        cursor.execute("""
            SELECT COALESCE(SUM(JUMLAH_PORSI), 0)
            FROM penjualan
            WHERE TANGGAL = %s
        """, (tanggal,))

        total_hari = int(cursor.fetchone()[0])

        st.session_state["pesan_penjualan"] = (
            f"Transaksi {order_id} berhasil disimpan! "
            f"Stok {len(pemakaian)} bahan baku telah diperbarui. "
            f"Total penjualan "
            f"{tanggal.strftime('%d-%m-%Y')}: "
            f"{total_hari} porsi."
        )

        st.rerun()

    except Exception as exc:

        if conn is not None and transaksi_dimulai:
            conn.rollback()

        st.error(
            f"Gagal menyimpan transaksi: {exc}"
        )

    finally:

        if cursor is not None:
            cursor.close()

        if conn is not None and conn.is_connected():
            conn.close()
