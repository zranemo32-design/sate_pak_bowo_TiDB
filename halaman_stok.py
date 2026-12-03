
import html

import streamlit as st
import pandas as pd
from database import get_connection


def tampilkan_halaman_stok():
    st.title("Data & Monitoring")
    st.subheader("Stok Persediaan Bahan Baku")

    conn = get_connection()

    try:
        stok = pd.read_sql(
            """
            SELECT
                ID_BAHAN,
                NAMA_BAHAN,
                KATEGORI,
                STOK_SAAT_INI,
                SATUAN,
                STOK_MINIMUM
            FROM bahan_baku
            ORDER BY NAMA_BAHAN
            """,
            conn
        )

        if stok.empty:
            st.info("Belum ada data bahan baku.")
            return

        stok = stok.rename(columns={
            "ID_BAHAN": "ID Bahan",
            "NAMA_BAHAN": "Nama Bahan",
            "KATEGORI": "Kategori",
            "STOK_SAAT_INI": "Stok Saat Ini",
            "SATUAN": "Satuan",
            "STOK_MINIMUM": "Stok Minimum"
        })

        stok["Status"] = stok.apply(
            lambda row: (
                "Menipis"
                if row["Stok Saat Ini"] <= row["Stok Minimum"]
                else "Aman"
            ),
            axis=1
        )

        menipis = stok[stok["Status"] == "Menipis"]
        if len(menipis):
            st.markdown(
                f'<div class="kotak-awas"><b>⚠️ {len(menipis)} bahan hampir habis (Menipis):</b> '
                + ", ".join(html.escape(n) for n in menipis["Nama Bahan"]) + '.</div>', unsafe_allow_html=True)
        else:
            st.markdown('<div class="kotak-ok"><b>✅ Semua bahan Aman.</b></div>', unsafe_allow_html=True)

        def _warna_status(v):
            return ("background-color:#FFF1E6;color:#8A4300;font-weight:700" if v == "Menipis"
                    else "background-color:#E8F6EE;color:#14633A;font-weight:700")

        st.dataframe(
            stok.style.map(_warna_status, subset=["Status"]),
            width="stretch",
            hide_index=True
        )
        st.caption("Status \"Menipis\" berarti stok sudah sama dengan atau di bawah Stok Minimum. "
                   "Stok otomatis berubah saat Anda mencatat transaksi di menu Transaksi Persediaan.")

    except Exception as e:
        st.error(f"Gagal mengambil data stok: {e}")

    finally:
        conn.close()
