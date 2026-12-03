import math
import pandas as pd
import streamlit as st
import plotly.graph_objects as go
from database import get_connection

# ============================================================
# PARAMETER TETAP RESEP (per 1 porsi)
# Standar ditetapkan dari perkiraan kebutuhan untuk 30 porsi:
# ayam 6 kg, arang 6 kg, bawang merah/putih/cabai masing-masing 0,75 kg,
# kecap 620 ml, lontong 28 buah, dan tusuk sate 300 buah.
# Nilai rentang menggunakan titik tengah agar perhitungan konsisten.
# Satuan harus disesuaikan dengan kolom SATUAN pada tabel bahan_baku.
# ============================================================
TAKARAN_PER_PORSI = {
    "daging ayam": 0.200,          # kg
    "arang": 0.200,                # kg
    "bawang merah": 0.025,          # kg
    "bawang putih": 0.025,          # kg
    "cabai": 0.025,                # kg
    "kecap": 0.020667,              # liter (620 ml / 30 porsi)
    "lontong": 0.933333,            # buah (28 buah / 30 porsi)
    "tusuk sate": 10.0,             # buah
    "kacang" : 0.03,            #kg
}

PERIODE_HISTORIS = 7
BOBOT_WMA = [0.50, 0.30, 0.20]  # terbaru ke terlama
BUFFER_PRODUKSI = 0.05         # 5 persen


def _angka(nilai, default=0.0):
    try:
        hasil = float(nilai)
        return default if math.isnan(hasil) else hasil
    except (TypeError, ValueError):
        return default


def _rupiah(nilai):
    return f"Rp{nilai:,.0f}".replace(",", ".")


def _format_angka(nilai):
    return f"{nilai:,.2f}".rstrip("0").rstrip(".").replace(",", "_").replace(".", ",").replace("_", ".")


def _ambil_data():
    conn = get_connection()
    try:
        penjualan = pd.read_sql(
            """SELECT TANGGAL, JUMLAH_PORSI
               FROM penjualan
               ORDER BY TANGGAL""", conn
        )

        dasar = "ID_BAHAN, NAMA_BAHAN, KATEGORI, STOK_SAAT_INI, SATUAN, STOK_MINIMUM"
        opsi_kolom = [
            dasar + ", HARGA_PER_SATUAN, KELIPATAN_BELI",
            dasar + ", HARGA_PER_SATUAN",
            dasar,
        ]
        bahan = None
        galat = None
        for kolom in opsi_kolom:
            try:
                bahan = pd.read_sql(
                    f"SELECT {kolom} FROM bahan_baku ORDER BY NAMA_BAHAN", conn
                )
                break
            except Exception as exc:
                galat = exc
        if bahan is None:
            raise galat

        if "HARGA_PER_SATUAN" not in bahan.columns:
            bahan["HARGA_PER_SATUAN"] = 0
        if "KELIPATAN_BELI" not in bahan.columns:
            bahan["KELIPATAN_BELI"] = 1
        return penjualan, bahan
    finally:
        conn.close()


def _hitung_forecast(penjualan):
    """WMA menggunakan maksimal 3 hari penjualan positif terbaru.

    Tanggal tanpa transaksi atau total penjualan 0 tidak ditampilkan pada
    grafik, tidak masuk total/rata-rata, dan tidak digunakan dalam WMA.
    """
    data = penjualan.copy()
    data["TANGGAL"] = pd.to_datetime(data["TANGGAL"], errors="coerce")
    data["JUMLAH_PORSI"] = pd.to_numeric(
        data["JUMLAH_PORSI"], errors="coerce"
    ).fillna(0)
    data = data.dropna(subset=["TANGGAL"])
    if data.empty:
        return None

    # Rekap transaksi menjadi total porsi per tanggal.
    harian = (
        data.assign(Tanggal=data["TANGGAL"].dt.normalize())
        .groupby("Tanggal", as_index=False)["JUMLAH_PORSI"]
        .sum()
        .rename(columns={"JUMLAH_PORSI": "Penjualan Aktual"})
        .sort_values("Tanggal")
    )

    # Hapus tanggal dengan total penjualan 0, lalu ambil 7 hari berjualan terakhir.
    harian_positif = (
        harian.loc[harian["Penjualan Aktual"] > 0]
        .tail(PERIODE_HISTORIS)
        .reset_index(drop=True)
        .copy()
    )
    if harian_positif.empty:
        return None

    # WMA hanya memakai maksimal 3 nilai penjualan positif terbaru.
    seri = harian_positif["Penjualan Aktual"].astype(float).tail(3).reset_index(drop=True)
    bobot = BOBOT_WMA[:len(seri)]
    total_bobot = sum(bobot)
    forecast = sum(
        nilai * bobot[i] for i, nilai in enumerate(reversed(seri.tolist()))
    ) / total_bobot

    tanggal_terakhir = harian_positif["Tanggal"].iloc[-1]
    target_harian = math.ceil(forecast * (1 + BUFFER_PRODUKSI))
    total_porsi = int(harian_positif["Penjualan Aktual"].sum())
    jumlah_hari_berjualan = len(harian_positif)

    return {
        "harian": harian_positif,
        "tanggal_akhir": tanggal_terakhir,
        "tanggal_forecast": tanggal_terakhir + pd.Timedelta(days=1),
        "forecast": forecast,
        "target": target_harian,
        "total": total_porsi,
        "rata_rata": total_porsi / jumlah_hari_berjualan,
        "jumlah_hari_dihitung": len(seri),
        "jumlah_hari_berjualan": jumlah_hari_berjualan,
    }


def tampilkan_halaman_perencanaan():
    st.markdown("""
    <style>
    .plan-header {background:linear-gradient(120deg,#17365D,#285887);padding:24px 28px;
      border-radius:14px;color:white;margin-bottom:18px;}
    .plan-header h2 {color:white!important;margin:0 0 5px 0;font-size:25px;}
    .plan-header p {color:#E5EDF7;margin:0;font-size:14px;}
    div[data-testid="stMetric"] {background:white;border:1px solid #E5EAF0;
      border-radius:11px;padding:13px 15px;}
    .status-ok {background:#EAF6EE;border:1px solid #B8DEC5;color:#17643A;
      border-radius:10px;padding:13px 16px;margin:8px 0;}
    .status-buy {background:#FFF3E8;border:1px solid #F2C9A5;color:#8A480B;
      border-radius:10px;padding:13px 16px;margin:8px 0;}
    </style>
    """, unsafe_allow_html=True)

    st.markdown(
        '<div class="plan-header"><h2>Perencanaan Kebutuhan Bahan Baku</h2>'
        '<p>Perkiraan penjualan, kebutuhan bahan, dan rekomendasi pembelian untuk produksi sate.</p></div>',
        unsafe_allow_html=True,
    )

    try:
        penjualan, bahan = _ambil_data()
    except Exception as exc:
        st.error(f"Data belum dapat dibaca dari database: {exc}")
        st.caption("Periksa koneksi MySQL serta tabel penjualan dan bahan_baku.")
        return

    if penjualan.empty:
        st.warning("Belum ada data penjualan untuk membuat perkiraan.")
        return
    if bahan.empty:
        st.warning("Data bahan baku belum tersedia.")
        return

    hasil_forecast = _hitung_forecast(penjualan)
    if hasil_forecast is None:
        st.warning("Belum ada transaksi dengan jumlah penjualan lebih dari nol.")
        return

    forecast = hasil_forecast["forecast"]
    target = hasil_forecast["target"]
    harian = hasil_forecast["harian"]

    st.subheader("1. Perkiraan Penjualan")
    m1, m2, m3 = st.columns(3)
    m1.metric("Total 7 hari bertransaksi", f"{hasil_forecast['total']:,}".replace(",", ".") + " porsi")
    m2.metric("Rata-rata hari bertransaksi", f"{hasil_forecast['rata_rata']:.1f} porsi")
    m3.metric("Perkiraan penjualan besok", f"{forecast:.1f} porsi")

    st.markdown("**Grafik Penjualan dan Peramalan**")
    grafik = go.Figure()
    grafik.add_trace(go.Scatter(
        x=harian["Tanggal"], y=harian["Penjualan Aktual"],
        mode="lines+markers", name="Penjualan aktual",
        line=dict(color="#24527A", width=3), marker=dict(size=7),
    ))
    grafik.add_trace(go.Scatter(
        x=[hasil_forecast["tanggal_akhir"], hasil_forecast["tanggal_forecast"]],
        y=[harian["Penjualan Aktual"].iloc[-1], forecast],
        mode="lines+markers", name="Perkiraan besok",
        line=dict(color="#E58A35", width=3, dash="dash"), marker=dict(size=9, symbol="diamond"),
    ))
    grafik.update_layout(
        height=330, template="plotly_white", margin=dict(l=10, r=10, t=20, b=10),
        xaxis_title="Tanggal", yaxis_title="Jumlah porsi",
        legend=dict(orientation="h", y=1.08, x=0),
    )
    st.plotly_chart(grafik, use_container_width=True)
    st.caption(
        f"Perkiraan menggunakan WMA dari maksimal 3 hari penjualan positif terbaru "
        f"(bobot 50%, 30%, dan 20%). Tanggal tanpa transaksi atau bernilai 0 "
        f"tidak ditampilkan dan tidak dihitung. Cadangan produksi 5%. "
        f"Target produksi besok dibulatkan menjadi {target} porsi."
    )

    st.divider()
    st.subheader("2. Kebutuhan Bahan Baku")
    st.write(f"Kebutuhan dihitung otomatis untuk target produksi **{target} porsi** berdasarkan takaran resep tetap.")

    hasil = []
    bahan_tidak_dikenal = []
    for _, row in bahan.iterrows():
        nama = str(row["NAMA_BAHAN"]).strip()
        kunci = nama.lower()
        takaran = TAKARAN_PER_PORSI.get(kunci, 0.0)
        if takaran <= 0:
            bahan_tidak_dikenal.append(nama)
        stok = _angka(row["STOK_SAAT_INI"])
        kebutuhan = takaran * target
        kekurangan = max(0.0, kebutuhan - stok)
        kelipatan = _angka(row["KELIPATAN_BELI"], 1.0)
        if kelipatan <= 0:
            kelipatan = 1.0
        rekomendasi = math.ceil(kekurangan / kelipatan - 1e-9) * kelipatan if kekurangan > 1e-9 else 0.0
        harga = _angka(row["HARGA_PER_SATUAN"])
        hasil.append({
            "Nama Bahan": nama,
            "Kebutuhan per Porsi": takaran,
            "Total Kebutuhan": kebutuhan,
            "Stok Saat Ini": stok,
            "Kekurangan": kekurangan,
            "Rekomendasi Beli": rekomendasi,
            "Satuan": str(row["SATUAN"]),
            "Harga Satuan (Rp)": harga,
            "Estimasi Biaya (Rp)": rekomendasi * harga,
            "Status": "Perlu pembelian" if kekurangan > 1e-9 else "Stok cukup",
        })

    hasil_df = pd.DataFrame(hasil)
    tampil = hasil_df[["Nama Bahan", "Total Kebutuhan", "Stok Saat Ini", "Satuan", "Status"]].copy()
    tampil = tampil.rename(columns={"Total Kebutuhan": "Kebutuhan Produksi"})
    st.dataframe(tampil, use_container_width=True, hide_index=True)

  

    st.divider()
    st.subheader("3. Rekomendasi Pembelian")
    perlu_beli = hasil_df[hasil_df["Status"] == "Perlu pembelian"].copy()
    total_biaya = float(hasil_df["Estimasi Biaya (Rp)"].sum())

    if perlu_beli.empty:
        st.markdown('<div class="status-ok"><b>Stok bahan baku mencukupi.</b><br>Tidak ada bahan yang perlu dibeli untuk target produksi ini.</div>', unsafe_allow_html=True)
    else:
        st.markdown('<div class="status-buy"><b>Beberapa bahan perlu dibeli.</b><br>Berikut jumlah pembelian yang disarankan berdasarkan kekurangan stok dan kelipatan pembelian.</div>', unsafe_allow_html=True)
        daftar = perlu_beli[["Nama Bahan", "Rekomendasi Beli", "Satuan", "Estimasi Biaya (Rp)"]].copy()
        daftar["Jumlah Pembelian"] = daftar.apply(
            lambda r: f"{_format_angka(r['Rekomendasi Beli'])} {r['Satuan']}", axis=1
        )
        daftar["Estimasi Biaya"] = daftar["Estimasi Biaya (Rp)"].apply(_rupiah)
        st.dataframe(
            daftar[["Nama Bahan", "Jumlah Pembelian", "Estimasi Biaya"]],
            use_container_width=True, hide_index=True,
        )

    st.metric("Estimasi total biaya pembelian", _rupiah(total_biaya))
    if not perlu_beli.empty:
        baris = [
            f"- {r['Nama Bahan']}: {_format_angka(r['Rekomendasi Beli'])} {r['Satuan']}"
            for _, r in perlu_beli.iterrows()
        ]
        st.markdown("**Ringkasan belanja**")
        st.code("Rencana belanja bahan baku\n" + "\n".join(baris) + f"\nEstimasi biaya: {_rupiah(total_biaya)}")

    st.caption(
        "Catatan: hasil merupakan estimasi berdasarkan data penjualan dan stok yang tercatat. "
        "Takaran resep bersifat tetap dan perlu divalidasi dengan pemilik UMKM sebelum digunakan sebagai standar produksi."
    )
