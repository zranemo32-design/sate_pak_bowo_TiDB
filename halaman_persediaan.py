
from decimal import Decimal

import streamlit as st
import pandas as pd
from database import get_connection


def tampilkan_halaman_persediaan():
    st.title("Transaksi Persediaan")
    st.caption("Pencatatan barang masuk dan barang keluar")

    # Tambahan: pesan sukses tetap terlihat setelah halaman dimuat ulang
    if "pesan_persediaan" in st.session_state:
        st.success(st.session_state.pop("pesan_persediaan"), icon="✅")

    conn = get_connection()

    try:
        bahan = pd.read_sql(
            """
            SELECT ID_BAHAN, NAMA_BAHAN, SATUAN, STOK_SAAT_INI
            FROM bahan_baku
            ORDER BY NAMA_BAHAN
            """,
            conn
        )

        if bahan.empty:
            st.warning("Belum ada data bahan baku.")
            return

        st.subheader("Form Transaksi")

        # Perbaikan: pilihan bahan berada di luar form supaya stok dan satuan
        # langsung ikut berubah saat bahan diganti (di dalam form tidak berubah).
        pilihan = st.selectbox(
            "Nama Bahan",
            bahan["ID_BAHAN"].tolist(),
            format_func=lambda x: (
                bahan.loc[bahan["ID_BAHAN"] == x, "NAMA_BAHAN"].iloc[0]
            )
        )

        data_bahan = bahan[bahan["ID_BAHAN"] == pilihan].iloc[0]

        with st.form("form_persediaan"):
            st.write(
                f"Stok saat ini: {float(data_bahan['STOK_SAAT_INI']):g} "
                f"{data_bahan['SATUAN']}"
            )

            jenis = st.selectbox(
                "Jenis Transaksi",
                ["Masuk", "Keluar"],
                format_func=lambda x: "Masuk (bahan baru dibeli)" if x == "Masuk" else "Keluar (bahan dipakai)"
            )

            jumlah = st.number_input(
                f"Jumlah ({data_bahan['SATUAN']})",
                min_value=0.01,
                step=1.0
            )

            harga = st.number_input(
                "Harga per Satuan (Rp)",
                min_value=0.0,
                step=1000.0
            )

            keterangan = st.text_input(
                "Keterangan",
                placeholder="Contoh: pembelian bahan atau pemakaian produksi"
            )

            simpan = st.form_submit_button("Simpan Transaksi", type="primary", width="stretch")

       
        if simpan:
            cursor = conn.cursor()

            try:
                cursor.execute(
                    """
                    SELECT STOK_SAAT_INI
                    FROM bahan_baku
                    WHERE ID_BAHAN = %s
                    FOR UPDATE
                    """,
                    (pilihan,)
                )

                hasil = cursor.fetchone()

                if hasil is None:
                    raise ValueError("Bahan baku tidak ditemukan.")

                stok = Decimal(hasil[0])
                jumlah_d = Decimal(str(jumlah)).quantize(Decimal('0.01'))

                if jenis == "Keluar" and jumlah_d > stok:
                    raise ValueError(
                        f"Stok tidak cukup. Stok tersedia: {stok}"
                    )

                stok_baru = (
                    stok + jumlah_d
                    if jenis == "Masuk"
                    else stok - jumlah_d
                )

                cursor.execute(
                    """
                    INSERT INTO transaksi_persediaan
                    (ID_BAHAN, JENIS_TRANSAKSI, JUMLAH,
                     HARGA_PER_SATUAN, KETERANGAN)
                    VALUES (%s, %s, %s, %s, %s)
                    """,
                    (
                        pilihan,
                        jenis,
                        jumlah_d,
                        harga,
                        keterangan.strip()
                    )
                )

                cursor.execute(
                    """
                    UPDATE bahan_baku
                    SET STOK_SAAT_INI = %s
                    WHERE ID_BAHAN = %s
                    """,
                    (stok_baru, pilihan)
                )

                conn.commit()

                st.session_state["pesan_persediaan"] = (
                    f"Transaksi berhasil disimpan. "
                    f"Stok terbaru: {stok_baru:f} {data_bahan['SATUAN']}."
                )
                st.rerun()

            except Exception as e:
                conn.rollback()
                st.error(f"Transaksi gagal: {e}")

            finally:
                cursor.close()

        st.divider()
        st.subheader("Riwayat Transaksi")

        riwayat = pd.read_sql(
            """
            SELECT
                t.ID_TRANSAKSI,
                t.TANGGAL,
                b.NAMA_BAHAN,
                t.JENIS_TRANSAKSI,
                t.JUMLAH,
                b.SATUAN,
                t.HARGA_PER_SATUAN,
                t.KETERANGAN
            FROM transaksi_persediaan t
            JOIN bahan_baku b
                ON t.ID_BAHAN = b.ID_BAHAN
            ORDER BY t.TANGGAL DESC, t.ID_TRANSAKSI DESC
            """,
            conn
        )

        st.dataframe(riwayat, width="stretch", hide_index=True)

    except Exception as e:
        st.error(f"Gagal mengambil data persediaan: {e}")

    finally:
        conn.close()
