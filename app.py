import html
import warnings

import pandas as pd
import streamlit as st

from database import cek_koneksi, get_connection
from halaman_penjualan import tampilkan_halaman_penjualan
from halaman_persediaan import tampilkan_halaman_persediaan
from halaman_stok import tampilkan_halaman_stok
from halaman_data_penjualan import tampilkan_halaman_data_penjualan
from halaman_perencanaan import tampilkan_halaman_perencanaan

warnings.filterwarnings("ignore", message="pandas only supports SQLAlchemy")

st.set_page_config(
    page_title="Sistem Informasi UMKM Sate Pak Bowo",
    page_icon="🍢",
    layout="wide"
)

st.markdown("""
<style>
    .stApp { background-color: #F4F7FB; color: #1E293B; }
    .block-container { max-width: 1250px; padding-top: 1.6rem; padding-bottom: 2rem; }
    h1, h2, h3 { color: #142D4E; }
    .stButton > button, .stLinkButton > a {
        background-color: #17365D; color: #FFFFFF !important;
        border: 1px solid #17365D; border-radius: 9px;
        min-height: 42px; font-weight: 600;
    }
    .stButton > button:hover, .stLinkButton > a:hover {
        background-color: #244B78; border-color: #244B78;
    }
    .menu-card {
        background-color: #FFFFFF; border: 1px solid #E2E8F0;
        border-radius: 14px; padding: 22px; min-height: 145px;
        margin-bottom: 12px; box-shadow: 0 3px 12px rgba(15,35,60,.04);
    }
    .menu-card h3 { color: #17365D; font-size: 19px; margin: 0 0 12px 0; }
    .menu-card p { color: #64748B; font-size: 14px; line-height: 1.7; margin: 0; }
    hr { border-color: #DCE4EE; }
    /* ===== Dekorasi tambahan (tampilan saja) ===== */
    header[data-testid="stHeader"] { background: transparent; }
    [data-testid="stToolbar"], [data-testid="stAppDeployButton"], footer { display: none !important; }

    /* Sidebar */
    section[data-testid="stSidebar"] {
        background: linear-gradient(180deg, #12294A 0%, #17365D 60%, #1F4A7C 100%);
    }
    section[data-testid="stSidebar"] * { color: #E6EEF8; }
    section[data-testid="stSidebar"] h2 { color: #FFFFFF; font-size: 22px; margin-bottom: 0; }
    section[data-testid="stSidebar"] hr { border-color: rgba(255,255,255,.18); }
    section[data-testid="stSidebar"] div[role="radiogroup"] { gap: 4px; width: 100%; align-items: stretch; }
    section[data-testid="stSidebar"] div[role="radiogroup"] label > div:first-child { display: none; }
    section[data-testid="stSidebar"] div[role="radiogroup"] label {
        display: flex; padding: 10px 14px; border-radius: 10px; width: 100%; box-sizing: border-box;
        transition: background .15s ease;
    }
    section[data-testid="stSidebar"] div[role="radiogroup"] label:hover { background: rgba(255,255,255,.10); }
    section[data-testid="stSidebar"] div[role="radiogroup"] label:has(input:checked) {
        background: rgba(255,255,255,.18); box-shadow: inset 4px 0 0 #F59E3F; font-weight: 700;
    }

    /* Banner judul halaman */
    .hero-page {
        background: linear-gradient(135deg, #17365D 0%, #2A5C94 100%);
        border-radius: 16px; padding: 22px 28px; margin-bottom: 18px;
        box-shadow: 0 6px 18px rgba(23,54,93,.16); position: relative; overflow: hidden;
    }
    .hero-page::after {
        content: ""; position: absolute; right: -40px; top: -40px; width: 180px; height: 180px;
        border-radius: 50%; background: rgba(245,158,63,.22);
    }
    .hero-page h2 { color: #FFFFFF !important; margin: 0 0 6px 0; font-size: 26px; position: relative; z-index: 1; }
    .hero-page p { color: #DCE8F5; margin: 0; font-size: 14.5px; line-height: 1.6; position: relative; z-index: 1; }

    /* Kartu menu Home */
    .menu-card { min-height: 175px; border-top: 5px solid #E8731A; transition: transform .15s ease, box-shadow .15s ease; }
    .menu-card:hover { transform: translateY(-3px); box-shadow: 0 8px 20px rgba(15,35,60,.10); }

    /* Form, angka, tabel, notifikasi */
    div[data-testid="stForm"] {
        background: #FFFFFF; border: 1px solid #E2E8F0; border-radius: 14px;
        padding: 20px 22px; box-shadow: 0 3px 12px rgba(15,35,60,.05);
    }
    div[data-testid="stFormSubmitButton"] button {
        background-color: #17365D; color: #FFFFFF; border: 1px solid #17365D;
        border-radius: 9px; min-height: 42px; font-weight: 600;
    }
    div[data-testid="stFormSubmitButton"] button:hover { background-color: #244B78; border-color: #244B78; color: #FFFFFF; }
    div[data-testid="stMetric"] {
        background: #FFFFFF; border: 1px solid #E2E8F0; border-radius: 12px;
        padding: 14px 16px; box-shadow: 0 2px 8px rgba(15,35,60,.05);
    }
    div[data-testid="stDataFrame"] {
        border: 1px solid #E2E8F0; border-radius: 12px; overflow: hidden;
        box-shadow: 0 2px 8px rgba(15,35,60,.04);
    }
    div[data-testid="stAlert"] { border-radius: 12px; }
    div[data-testid="stExpander"] { background: #FFFFFF; border-radius: 12px; }
    .stDownloadButton > button { border-radius: 9px; border: 1px solid #17365D; color: #17365D; font-weight: 600; }
    .footer-note { text-align: center; color: #94A3B8; font-size: 12.5px; margin-top: 28px; }
</style>
""", unsafe_allow_html=True)

# ===== Keterbacaan untuk pengguna usia lanjut (menambah, tidak mengganti gaya di atas) =====
st.markdown("""
<style>
    html { font-size: 17px; }
    .stButton > button, .stDownloadButton > button, .stLinkButton > a,
    div[data-testid="stFormSubmitButton"] button { min-height: 52px; font-size: 1.05rem; }
    .stButton > button p, .stDownloadButton > button p, div[data-testid="stFormSubmitButton"] button p {
        font-size: 1.1rem !important; font-weight: 700 !important; }
    label p { font-size: 1.02rem !important; font-weight: 600; }
    [data-testid="stCaptionContainer"], [data-testid="stCaptionContainer"] p { color: #475569 !important; font-size: .97rem !important; }
    .menu-card p { color: #475569; font-size: 15px; }
    section[data-testid="stSidebar"] [data-testid="stCaptionContainer"], section[data-testid="stSidebar"] [data-testid="stCaptionContainer"] p { color: #C9D8EA !important; }
    div[data-testid="stExpander"] summary p { font-size: 1.05rem !important; font-weight: 600; }
    .kotak-awas { background: #FFF1E6; border: 2px solid #F59E3F; border-radius: 14px; padding: 14px 18px; color: #7A3A00; margin-bottom: 12px; }
    .kotak-ok { background: #E8F6EE; border: 2px solid #5CB985; border-radius: 14px; padding: 14px 18px; color: #14532D; margin-bottom: 12px; }
</style>
""", unsafe_allow_html=True)




PAGES = [
    "Home",
    "Input Penjualan",
    "Transaksi Persediaan",
    "Data Penjualan",
    "Stok Persediaan",
    "Perencanaan"
]

# Satu sumber kebenaran untuk halaman aktif: key radio sidebar.
if st.session_state.get("sidebar_navigation") not in PAGES:
    st.session_state["sidebar_navigation"] = "Home"


def buka_halaman(nama):
    """Dipakai sebagai on_click; mengubah state radio sebelum widget dibuat ulang."""
    st.session_state["sidebar_navigation"] = nama

with st.sidebar:
    st.markdown("## 🍢 Sate Pak Bowo")
    st.caption("Sistem Informasi Operasional")
    st.divider()
    st.radio(
        "Navigasi",
        PAGES,
        format_func=lambda x: {
            "Home": "⌂  Home",
            "Input Penjualan": "＋  Input Penjualan",
            "Transaksi Persediaan": "⇄  Transaksi Persediaan",
            "Data Penjualan": "▤  Data Penjualan",
            "Stok Persediaan": "▦  Stok Persediaan",
            "Perencanaan": "▥  Perencanaan Bahan Baku",
        }[x],
        key="sidebar_navigation"
    )
    st.divider()
    st.caption("Pencatatan · Monitoring · Perencanaan")

# ===== Pastikan database siap; bila belum, tampilkan petunjuk berbahasa awam =====
_db_ok, _db_masalah = cek_koneksi()
if not _db_ok:
    _judul, _langkah = _db_masalah
    st.markdown(f'<div class="kotak-awas"><b>⚠️ {_judul}</b><br>{_langkah}</div>', unsafe_allow_html=True)
    st.stop()
halaman = st.session_state["sidebar_navigation"]

HEADER_HALAMAN = {
    "Home": ("🍢", "Sate Pak Bowo", "Selamat datang! Pilih menu di bawah ini atau lewat sidebar untuk mulai bekerja."),
    "Input Penjualan": ("🧾", "Input Penjualan", "Catat transaksi penjualan sate harian: tanggal, jumlah porsi, harga, dan metode penjualan."),
    "Transaksi Persediaan": ("📦", "Transaksi Persediaan", "Catat bahan baku yang masuk dan keluar, lalu pantau riwayat transaksinya."),
    "Data Penjualan": ("📊", "Data Penjualan", "Pantau dan telusuri riwayat transaksi penjualan yang tersimpan di database."),
    "Stok Persediaan": ("🥩", "Stok Persediaan", "Lihat kondisi stok setiap bahan baku dan bahan yang mendekati batas minimum."),
}


def tampilkan_header(nama):
    """Banner judul halaman (tampilan saja). Judul bawaan halaman disembunyikan agar tidak ganda."""
    if nama not in HEADER_HALAMAN:
        return
    ikon, judul, deskripsi = HEADER_HALAMAN[nama]
    st.markdown(
        f'<div class="hero-page"><h2>{ikon} {judul}</h2><p>{deskripsi}</p></div>'
        '<style>.block-container h1 { display: none; }</style>',
        unsafe_allow_html=True,
    )


def ringkasan_hari_ini():
    """Tambahan di Home: penjualan hari ini dan bahan yang hampir habis."""
    conn = get_connection()
    try:
        hari_ini = pd.read_sql(
            "SELECT COALESCE(SUM(JUMLAH_PORSI),0) AS porsi, "
            "COALESCE(SUM(JUMLAH_PORSI*HARGA_PER_PORSI),0) AS uang "
            "FROM penjualan WHERE TANGGAL = CURDATE()", conn)
        menipis = pd.read_sql(
            "SELECT NAMA_BAHAN FROM bahan_baku WHERE STOK_SAAT_INI <= STOK_MINIMUM ORDER BY NAMA_BAHAN", conn)
    finally:
        conn.close()
    k1, k2 = st.columns(2)
    k1.metric("Terjual hari ini", f"{int(hari_ini['porsi'].iloc[0])} porsi")
    k2.metric("Uang masuk hari ini", f"Rp{float(hari_ini['uang'].iloc[0]):,.0f}".replace(",", "."))
    if menipis.empty:
        st.markdown('<div class="kotak-ok"><b>✅ Semua bahan masih aman.</b></div>', unsafe_allow_html=True)
    else:
        st.markdown(f'<div class="kotak-awas"><b>⚠️ {len(menipis)} bahan hampir habis:</b> '
                    + ", ".join(html.escape(n) for n in menipis["NAMA_BAHAN"]) + '.<br>Buka menu <b>Perencanaan Bahan Baku</b> '
                    'untuk melihat apa yang perlu dibeli.</div>', unsafe_allow_html=True)


tampilkan_header(halaman)

if halaman == "Home":
    st.title("Sate Pak Bowo")
    st.caption("Sistem Informasi Operasional dan Persediaan UMKM")
    st.info("Kelola penjualan, persediaan bahan baku, dan perencanaan operasional dalam satu sistem.")
    try:
        ringkasan_hari_ini()
    except Exception as e:  # noqa: BLE001
        st.warning(f"Ringkasan hari ini belum bisa ditampilkan: {e}")
    st.divider()
    st.subheader("Menu Utama")
    st.caption("Pilih menu untuk mulai menggunakan sistem.")
    kolom1, kolom2 = st.columns(2, gap="large")
    with kolom1:
        st.markdown('<div class="menu-card"><h3>01 &nbsp; Input Data</h3><p>Catat transaksi penjualan serta barang masuk dan keluar untuk kebutuhan persediaan.</p></div>', unsafe_allow_html=True)
        a, b = st.columns(2)
        with a:
            st.button("Input Penjualan →", key="home_input_sales", width="stretch", on_click=buka_halaman, args=("Input Penjualan",))
        with b:
            st.button("Transaksi Stok →", key="home_input_stock", width="stretch", on_click=buka_halaman, args=("Transaksi Persediaan",))
    with kolom2:
        st.markdown('<div class="menu-card"><h3>02 &nbsp; Data & Monitoring</h3><p>Pantau riwayat penjualan dan kondisi stok bahan baku yang tersimpan di database.</p></div>', unsafe_allow_html=True)
        a, b = st.columns(2)
        with a:
            st.button("Data Penjualan →", key="home_monitor_sales", width="stretch", on_click=buka_halaman, args=("Data Penjualan",))
        with b:
            st.button("Stok Bahan →", key="home_monitor_stock", width="stretch", on_click=buka_halaman, args=("Stok Persediaan",))
    kolom3, kolom4 = st.columns(2, gap="large")
    with kolom3:
        st.markdown('<div class="menu-card"><h3>03 &nbsp; Perencanaan</h3><p>Gunakan data historis untuk memperkirakan penjualan, menetapkan target produksi, dan menghitung kebutuhan bahan baku.</p></div>', unsafe_allow_html=True)
        st.button("Buka Perencanaan →", key="home_planning", width="stretch", on_click=buka_halaman, args=("Perencanaan",))
    with kolom4:
        st.markdown('<div class="menu-card"><h3>04 &nbsp; Dashboard Analitik</h3><p>Akses visualisasi penjualan dan analisis usaha melalui dashboard Power BI.</p></div>', unsafe_allow_html=True)
        powerbi_url = "https://app.powerbi.com/groups/me/reports/5a320a82-bd7c-4275-b852-3beaece35245/8e4aeb4c9a8b443646a3?experience=power-bi"
        st.link_button("Buka Dashboard Power BI →", powerbi_url, width="stretch")
    st.divider()
    st.caption("Sistem Informasi Operasional dan Persediaan UMKM Sate Pak Bowo")
elif halaman == "Input Penjualan":
    tampilkan_halaman_penjualan()
elif halaman == "Transaksi Persediaan":
    tampilkan_halaman_persediaan()
elif halaman == "Data Penjualan":
    tampilkan_halaman_data_penjualan()
elif halaman == "Stok Persediaan":
    tampilkan_halaman_stok()
elif halaman == "Perencanaan":
    tampilkan_halaman_perencanaan()

st.markdown('<div class="footer-note">Sate Pak Bowo · Sistem Informasi Operasional dan Persediaan UMKM</div>', unsafe_allow_html=True)
