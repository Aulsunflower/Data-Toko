"""Titik masuk DataKita AI. Jalankan: streamlit run app.py"""
from zoneinfo import ZoneInfo

import pandas as pd
import streamlit as st

from components.sidebar import sidebar_filter
from components.styling import pasang_css
from utils.data_loader import muat_data_demo

st.set_page_config(page_title="Data Toko", page_icon="📊", layout="wide")

halaman = [
    st.Page("pages/1_Beranda.py", title="Beranda", icon="🏠", default=True),
    st.Page("pages/3_Dashboard_Penjualan.py", title="Dashboard Penjualan", icon="🛍️", url_path="dashboard-penjualan"),
    st.Page("pages/4_Analisis_Produk.py", title="Analisis Produk", icon="📦", url_path="analisis-produk"),
    st.Page("pages/5_Analisis_Keuntungan.py", title="Analisis Keuntungan", icon="💹", url_path="analisis-keuntungan"),
    st.Page("pages/6_Analisis_Stok.py", title="Analisis Stok", icon="🏬", url_path="analisis-stok"),
    st.Page("pages/7_Prediksi_Penjualan.py", title="Prediksi Penjualan", icon="🔮", url_path="prediksi-penjualan"),
    st.Page("pages/8_AI_Data_Analyst.py", title="AI Data Analyst", icon="🤖", url_path="ai-data-analyst"),
    st.Page("pages/9_Laporan.py", title="Laporan", icon="📑", url_path="laporan"),
]
navigasi = st.navigation(halaman)

hari_ini = pd.Timestamp.now(tz=ZoneInfo("Asia/Makassar")).tz_localize(None).normalize()

data = muat_data_demo(hari_ini.date().isoformat())
sumber = "Data demo"

st.session_state.data = data
st.session_state.sumber = sumber
st.session_state.opsi = sidebar_filter(data, hari_ini, sumber)
pasang_css(st.session_state.opsi["gelap"])
navigasi.run()