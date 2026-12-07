"""Sidebar: logo, tema, dan filter global."""
import pandas as pd
import streamlit as st

from components.charts import BULAN

CEPAT = ["Hari Ini", "7 Hari Terakhir", "30 Hari Terakhir", "Bulan Ini", "Tahun Ini", "Semua Data"]
LOGO = ('<svg xmlns="http://www.w3.org/2000/svg" width="190" height="40" viewBox="0 0 190 40">'
        '<rect width="40" height="40" rx="12" fill="#7952B3"/><path d="M9 31V21h5v10zm9 0V9h5v22zm9 0V16h5v15z" fill="#fff"/>'
        '<text x="50" y="27" font-family="Arial,sans-serif" font-size="20" font-weight="bold" fill="#21B6A8">Data Toko</text></svg>')
PILIHAN = ["f_tahun", "f_bulan", "f_kategori", "f_produk", "f_bayar", "f_kasir"]


def _rentang(label, awal, akhir, hari_ini):
    mulai = {"Hari Ini": hari_ini, "7 Hari Terakhir": hari_ini - pd.Timedelta(days=6),
             "30 Hari Terakhir": hari_ini - pd.Timedelta(days=29), "Bulan Ini": hari_ini.replace(day=1),
             "Tahun Ini": hari_ini.replace(month=1, day=1), "Semua Data": awal}[label]
    selesai = akhir if label == "Semua Data" else hari_ini
    return mulai.date(), selesai.date()


def _set_cepat(label, awal, akhir, hari_ini):
    st.session_state.f_tanggal = _rentang(label, awal, akhir, hari_ini)
    for k in PILIHAN:
        st.session_state[k] = []


def sidebar_filter(df: pd.DataFrame, hari_ini: pd.Timestamp, sumber: str = "Data demo") -> dict:
    awal, akhir = df["Tanggal Transaksi"].min(), df["Tanggal Transaksi"].max()
    st.logo(LOGO, size="large")
    with st.sidebar:
        gelap = st.toggle("🌙 Mode gelap", key="gelap")
        st.caption(f"📁 {sumber}")
        st.markdown("#### 🎛️ Filter Global")
        if "f_tanggal" not in st.session_state:
            st.session_state.f_tanggal = _rentang("30 Hari Terakhir", awal, akhir, hari_ini)
        kolom = st.columns(2)
        for i, label in enumerate(CEPAT):
            kolom[i % 2].button(label, on_click=_set_cepat, args=(label, awal, akhir, hari_ini), width="stretch")
        tanggal = st.date_input("Rentang tanggal", key="f_tanggal", format="DD/MM/YYYY",
                                min_value=min(awal, hari_ini.replace(month=1, day=1)).date(),
                                max_value=max(akhir, hari_ini).date())
        with st.expander("Filter lanjutan"):
            f = {
                "tahun": st.multiselect("Tahun", sorted(df["Tanggal Transaksi"].dt.year.unique().tolist()), key="f_tahun"),
                "bulan": st.multiselect("Bulan", list(range(1, 13)), format_func=lambda b: BULAN[b - 1], key="f_bulan"),
                "Kategori Produk": st.multiselect("Kategori produk", sorted(df["Kategori Produk"].unique()), key="f_kategori"),
            }
            produk = df[df["Kategori Produk"].isin(f["Kategori Produk"])] if f["Kategori Produk"] else df
            opsi = sorted(produk["Nama Produk"].unique())
            if "f_produk" in st.session_state:
                st.session_state.f_produk = [p for p in st.session_state.f_produk if p in opsi]
            f["Nama Produk"] = st.multiselect("Nama produk", opsi, key="f_produk")
            f["Metode Pembayaran"] = st.multiselect("Metode pembayaran", sorted(df["Metode Pembayaran"].unique()), key="f_bayar")
            f["Nama Kasir"] = st.multiselect("Kasir", sorted(df["Nama Kasir"].unique()), key="f_kasir")
        biaya = st.number_input("Biaya operasional per bulan (Rp)", min_value=0, step=500000, key="biaya",
                                help="Sewa, listrik, gaji, dan lainnya. Diperlukan untuk menghitung keuntungan bersih.")
    # pemilih tanggal baru berisi satu tanggal saat pengguna belum selesai memilih
    mulai, selesai = (tanggal[0], tanggal[-1]) if tanggal else (awal, akhir)
    return dict(filter=f, mulai=pd.Timestamp(mulai), selesai=pd.Timestamp(selesai), biaya=biaya, gelap=gelap)
