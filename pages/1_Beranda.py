import pandas as pd
import streamlit as st

from components import charts
from components.kpi_cards import tampilkan_kpi
from components.styling import BIRU, HIJAU, KUNING, MERAH, ORANYE, TOSKA, UNGU
from utils.calculations import insight_otomatis, perubahan, ringkasan, rupiah, stok_menipis
from utils.data_processor import jumlah_hari, periode_sebelumnya, saring

semua, opsi = st.session_state.data, st.session_state.opsi
mulai, selesai, f, gelap = opsi["mulai"], opsi["selesai"], opsi["filter"], opsi["gelap"]

st.html('<div class="hero"><h1>📊 Data Toko </h1>'
        '<p style="font-size:18px">Ubah Data Penjualan Menjadi Keputusan Bisnis!</p>'
        f'<p style="opacity:.85">Periode {mulai:%d/%m/%Y} – {selesai:%d/%m/%Y} · {st.session_state.get("sumber", "Data demo")}</p></div>')

df = saring(semua, f, mulai, selesai)
if df.empty:
    st.info("Tidak ada transaksi untuk kombinasi filter ini. Perluas rentang tanggal atau tekan **Semua Data**.")
    st.stop()

hari = jumlah_hari(f, mulai, selesai)
kini = ringkasan(df, hari, opsi["biaya"])
df_lalu, m2, s2 = periode_sebelumnya(semua, f, mulai, selesai)
lalu = ringkasan(df_lalu, (s2 - m2).days + 1, opsi["biaya"]) if df_lalu is not None and not df_lalu.empty else None


def kartu(ikon, judul, kunci, warna, fmt="rp"):
    n, p = kini[kunci], lalu[kunci] if lalu else None
    if n is None:
        banding = "Isi biaya operasional di sidebar"
    elif p is None:
        banding = "Periode sebelumnya tidak tersedia"
    else:
        banding = "Sebelumnya: " + (rupiah(p) if fmt == "rp" else f"{p:,.0f}".replace(",", "."))
    return dict(ikon=ikon, judul=judul, nilai=n, format=fmt, warna=warna, banding=banding, delta=perubahan(n, p))


tumbuh = perubahan(kini["pendapatan"], lalu["pendapatan"]) if lalu else None
daftar = [
    kartu("💰", "Total Pendapatan", "pendapatan", UNGU),
    kartu("🏷️", "Total Modal", "modal", ORANYE),
    kartu("📈", "Keuntungan Kotor", "kotor", HIJAU),
    kartu("💎", "Keuntungan Bersih", "bersih", TOSKA),
    kartu("🧾", "Total Transaksi", "transaksi", BIRU, "angka"),
    kartu("📦", "Total Produk Terjual (unit)", "unit", KUNING, "angka"),
    kartu("📅", "Rata-rata Pendapatan Harian", "harian", MERAH),
    kartu("🛒", "Rata-rata Nilai Transaksi", "nilai_transaksi", UNGU),
    dict(ikon="🚀", judul="Pertumbuhan Penjualan", nilai=tumbuh, format="persen", warna=TOSKA, delta=tumbuh,
         banding=f"vs {m2:%d/%m/%y} – {s2:%d/%m/%y}" if lalu else "Periode sebelumnya tidak tersedia"),
]
tampilkan_kpi(daftar, gelap)

KONFIG = {"displaylogo": False, "scrollZoom": False}


def panel(kunci, judul, fig):
    with st.container(key=f"panel_{kunci}"):
        st.markdown(f"#### {judul}")
        st.plotly_chart(fig, theme=None, width="stretch", config=KONFIG, key=f"g_{kunci}")


kiri, kanan = st.columns([2, 1])
with kiri:
    panel("tren", "📈 Tren Pendapatan Harian", charts.tren_harian(df, mulai, selesai, gelap))
with kanan:
    with st.container(key="panel_insight"):
        st.markdown("#### ✨ Insight Otomatis")
        butir = insight_otomatis(df, kini, lalu)
        menipis = stok_menipis(semua, selesai)
        if f["Kategori Produk"] or f["Nama Produk"]:
            menipis = menipis[menipis.index.isin(df["Nama Produk"])]
        if not menipis.empty:
            nama = ", ".join(f"{n} ({r['Stok Akhir']:.0f} unit)" for n, r in menipis.head(3).iterrows())
            butir.append(("awas", f"⚠️ <b>{len(menipis)} produk</b> diperkirakan habis dalam 7 hari: {nama}."))
        for jenis, teks in butir:
            st.html(f'<div class="insight {jenis}">{teks}</div>')
        st.caption("Dihitung dengan aturan dari data aktual. Analisis AI generatif hadir di tahap 8.")

panel("bulan", "📊 Pendapatan, Modal, dan Keuntungan Kotor per Bulan", charts.bulanan(df, gelap))
a, b = st.columns(2)
with a:
    panel("donat", "🍩 Pendapatan per Kategori", charts.donat_kategori(df, gelap))
with b:
    panel("laris", "🏆 Produk Terlaris", charts.produk_terlaris(df, gelap))
