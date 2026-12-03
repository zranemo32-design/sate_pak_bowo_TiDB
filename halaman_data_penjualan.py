
import streamlit as st
import pandas as pd
from database import get_connection


def tampilkan_halaman_data_penjualan():
    st.title("Data Penjualan")
    st.caption("Monitoring dan riwayat transaksi penjualan sate.")

    # Pesan setelah transaksi berhasil dihapus
    if "pesan_hapus" in st.session_state:
        st.success(st.session_state.pop("pesan_hapus"), icon="✅")

    conn = get_connection()

    try:
        query = """
            SELECT
                ID AS `ID`,
                ORDER_ID AS `Order ID`,
                TANGGAL AS `Tanggal`,
                JUMLAH_PORSI AS `Jumlah Porsi`,
                HARGA_PER_PORSI AS `Harga per Porsi`,
                METODE_PENJUALAN AS `Metode Penjualan`,
                JUMLAH_PORSI * HARGA_PER_PORSI AS `Total Penjualan`
            FROM penjualan
            ORDER BY TANGGAL DESC, ID DESC
        """

        df = pd.read_sql(query, conn)

        if df.empty:
            st.info("Belum ada transaksi penjualan.")

        else:
            df["Tanggal"] = pd.to_datetime(df["Tanggal"])

            # Filter tanggal
            tanggal_min = df["Tanggal"].min().date()
            tanggal_max = df["Tanggal"].max().date()

            rentang = st.date_input(
                "Filter Tanggal Penjualan",
                value=(tanggal_min, tanggal_max)
            )

            if isinstance(rentang, (tuple, list)) and len(rentang) == 2:
                mulai, akhir = rentang

                tampilan = df[
                    (df["Tanggal"].dt.date >= mulai) &
                    (df["Tanggal"].dt.date <= akhir)
                ]

            elif isinstance(rentang, (tuple, list)) and len(rentang) == 1:
                tampilan = df[
                    df["Tanggal"].dt.date == rentang[0]
                ]

            else:
                tampilan = df

            # CSS untuk memperkecil KPI
            st.markdown("""
            <style>
            div[data-testid="stMetric"] {
                padding: 12px 14px;
            }

            div[data-testid="stMetricLabel"] {
                font-size: 14px !important;
            }

            div[data-testid="stMetricValue"],
            div[data-testid="stMetricValue"] div,
            div[data-testid="stMetricValue"] span {
                font-size: 24px !important;
                line-height: 1.2 !important;
            }
            </style>
            """, unsafe_allow_html=True)

            # Ringkasan KPI
            m1, m2, m3 = st.columns(3)

            total_transaksi = len(tampilan)
            total_porsi = int(tampilan["Jumlah Porsi"].sum())
            total_penjualan = tampilan["Total Penjualan"].sum()

            m1.metric(
                "Jumlah transaksi",
                f"{total_transaksi:,}".replace(",", ".")
            )

            m2.metric(
                "Total porsi",
                f"{total_porsi:,}".replace(",", ".")
            )

            m3.metric(
                "Total penjualan",
                f"Rp{total_penjualan:,.0f}".replace(",", ".")
            )

            # Tabel riwayat penjualan
            st.subheader("Riwayat Penjualan")

            tampilan_display = tampilan.drop(
                columns=["ID"]
            ).copy()

            tampilan_display["Tanggal"] = (
                tampilan_display["Tanggal"].dt.strftime("%d/%m/%Y")
            )

            st.dataframe(
                tampilan_display,
                width="stretch",
                height=350,
                hide_index=True
            )

            st.caption(
                f"Jumlah transaksi: {len(tampilan):,}".replace(",", ".")
            )

            # Ekspor CSV
            st.download_button(
                "Simpan data ini ke file CSV/Excel (cadangan)",
                data=tampilan_display.to_csv(
                    index=False
                ).encode("utf-8-sig"),
                file_name="riwayat_penjualan.csv",
                mime="text/csv",
                width="stretch"
            )

            st.divider()

            # Hapus transaksi
            st.subheader("Hapus Transaksi")

            ringkas = {
                int(r["ID"]):
                f"{r['Order ID']} - "
                f"{r['Tanggal']:%d-%m-%Y} - "
                f"{int(r['Jumlah Porsi'])} porsi - "
                f"{r['Metode Penjualan']}"
                for _, r in tampilan.iterrows()
            }

            if ringkas:
                id_hapus = st.selectbox(
                    "Pilih transaksi yang ingin dihapus",
                    list(ringkas.keys()),
                    format_func=lambda i: ringkas[i]
                )

                yakin = st.checkbox(
                    "Saya yakin ingin menghapus transaksi ini"
                )

                if st.button(
                    "Hapus Transaksi",
                    type="primary"
                ):
                    if yakin:
                        cursor = conn.cursor()

                        cursor.execute(
                            "DELETE FROM penjualan WHERE ID = %s",
                            (id_hapus,)
                        )

                        conn.commit()
                        cursor.close()

                        st.session_state["pesan_hapus"] = (
                            f"Transaksi "
                            f"{ringkas[id_hapus].split(' - ')[0]} "
                            f"berhasil dihapus."
                        )

                        st.rerun()

                    else:
                        st.warning(
                            "Centang konfirmasi sebelum menghapus."
                        )

    except Exception as e:
        st.error(f"Gagal memuat data penjualan: {e}")

    finally:
        conn.close()
