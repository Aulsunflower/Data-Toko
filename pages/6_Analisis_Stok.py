import pandas as pd
import streamlit as st

from components import charts
from components.kpi_cards import tampilkan_kpi
from components.page_utils import kartu_bebas, mulai_halaman, panel
from components.styling import MERAH, ORANYE, TOSKA, UNGU
from utils.analytics import STATUS_URUT, analisis_stok, stok_harian

ctx = mulai_halaman("🏬 Analisis Stok", "Cegah kehabisan barang dan kurangi modal yang mengendap di gudang.", butuh_data=False)
gelap = ctx.gelap

if not ctx.info["ada_stok"]:
    st.warning("Data Anda tidak memiliki kolom stok (**Stok Akhir**), sehingga analisis stok belum dapat ditampilkan. "
               "Tambahkan kolom stok lewat menu **Unggah Data**.")
    st.stop()

target = st.slider("Target kecukupan stok (hari)", 3, 60, 14, key="target_stok",
                   help="Dipakai untuk menghitung saran jumlah restock: laju jual harian × target hari − stok saat ini.")
t = analisis_stok(ctx.tanpa_tanggal, ctx.selesai, target)
if t.empty:
    st.info("Tidak ada data stok untuk produk dan tanggal yang dipilih. Perluas rentang tanggal atau ubah filter produk.")
    st.stop()

jumlah = t["Status"].value_counts()
butuh = t[t["Status"].isin(["Habis", "Kritis", "Menipis"])]
mati = t[t["Status"].isin(["Berlebih", "Tidak Bergerak"])]
tampilkan_kpi([
    kartu_bebas("🏷️", "Produk Dipantau", len(t), "angka", UNGU, f"Posisi stok per {ctx.selesai:%d/%m/%Y}"),
    kartu_bebas("🚨", "Perlu Restock Segera", len(butuh), "angka", MERAH, "Habis, kritis, atau menipis (≤ 7 hari)"),
    kartu_bebas("💰", "Nilai Persediaan", t["Nilai Persediaan"].sum(), "rp", TOSKA, "Stok × harga beli terakhir"),
    kartu_bebas("🧊", "Stok Berlebih / Diam", len(mati), "angka", ORANYE,
                f"Modal tertahan {int(mati['Nilai Persediaan'].sum()):,}".replace(",", ".") if len(mati) else "Tidak ada"),
], gelap)

if len(butuh):
    nama = ", ".join(f"<b>{n}</b> ({r['Stok']:.0f} unit)" for n, r in butuh.head(4).iterrows())
    st.html(f'<div class="insight buruk">🚨 {len(butuh)} produk perlu segera diisi ulang: {nama}.</div>')
else:
    st.html('<div class="insight baik">✅ Tidak ada produk yang diperkirakan habis dalam 7 hari.</div>')
if len(mati):
    st.html(f'<div class="insight awas">🧊 {len(mati)} produk stoknya cukup untuk lebih dari 30 hari atau tidak bergerak. '
            'Tahan pembelian dan pertimbangkan promosi untuk melepas stok.</div>')

a, b = st.columns([3, 2])
with a:
    panel("status_stok", "📊 Perkiraan Sisa Hari per Produk", charts.status_stok(t, gelap))
with b:
    ringkas = pd.DataFrame({"Status": STATUS_URUT, "Jumlah Produk": [int(jumlah.get(s, 0)) for s in STATUS_URUT]})
    with st.container(key="panel_ringkas_status"):
        st.markdown("#### 🚦 Ringkasan Status")
        st.dataframe(ringkas, hide_index=True, width="stretch")
        st.caption("**Kritis** ≤ 3 hari · **Menipis** ≤ 7 hari · **Aman** ≤ 30 hari · **Berlebih** > 30 hari · "
                   "**Tidak Bergerak** = tidak terjual 30 hari terakhir. Laju jual dihitung dari 30 hari sebelum tanggal akhir.")

# ---------------------------------------------------------------- tabel & restock
with st.container(key="panel_tabel_stok"):
    st.markdown("#### 📋 Daftar Stok dan Saran Restock")
    filter_status = st.multiselect("Tampilkan status", STATUS_URUT, default=[s for s in STATUS_URUT if s != "Aman"], key="f_status_stok")
    tampil = t[t["Status"].isin(filter_status)] if filter_status else t
    tampil = tampil.assign(**{"Sisa Hari": tampil["Sisa Hari"].where(tampil["Sisa Hari"].apply(lambda x: x != float("inf")))})
    st.dataframe(
        tampil[["Kategori", "Stok", "Laju Jual/Hari", "Sisa Hari", "Status", "Saran Restock (unit)", "Nilai Persediaan", "Terakhir Terjual"]],
        width="stretch", height=380,
        column_config={"Stok": st.column_config.NumberColumn(format="%d"),
                       "Laju Jual/Hari": st.column_config.NumberColumn(format="%.1f"),
                       "Sisa Hari": st.column_config.NumberColumn(format="%.1f"),
                       "Saran Restock (unit)": st.column_config.NumberColumn(format="%d"),
                       "Nilai Persediaan": st.column_config.NumberColumn(format="Rp %d"),
                       "Terakhir Terjual": st.column_config.DateColumn(format="DD/MM/YYYY")})
    daftar_beli = t[t["Saran Restock (unit)"] > 0][["Kategori", "Stok", "Saran Restock (unit)", "Harga Beli"]].copy()
    daftar_beli["Perkiraan Biaya"] = daftar_beli["Saran Restock (unit)"] * daftar_beli["Harga Beli"]
    st.caption(f"Total saran restock: **{len(daftar_beli)} produk**, perkiraan biaya "
               f"**Rp {daftar_beli['Perkiraan Biaya'].sum():,.0f}**.".replace(",", "."))
    st.download_button("⬇️ Unduh daftar belanja restock (CSV)", daftar_beli.reset_index().to_csv(index=False).encode("utf-8-sig"),
                       "daftar_restock.csv", "text/csv")

# ---------------------------------------------------------------- pergerakan
a, b = st.columns(2)
with a:
    if ctx.info["ada_masuk"] and not ctx.df.empty:
        panel("masuk_keluar", "🔄 Stok Masuk vs Terjual per Bulan", charts.stok_masuk_keluar(ctx.df, gelap))
    else:
        with st.container(key="panel_masuk_kosong"):
            st.markdown("#### 🔄 Stok Masuk vs Terjual per Bulan")
            st.info("Tersedia bila data memiliki kolom **Stok Masuk** dan ada transaksi pada periode terpilih.")
with b:
    with st.container(key="panel_stok_produk"):
        st.markdown("#### 📉 Pergerakan Stok Produk")
        pilih = st.selectbox("Produk", list(t.index), key="produk_stok")
        s = stok_harian(ctx.tanpa_tanggal[ctx.tanpa_tanggal["Tanggal Transaksi"] <= ctx.selesai], pilih)
        s = s[s.index >= ctx.mulai] if (s.index >= ctx.mulai).sum() >= 2 else s
        if len(s) >= 2:
            st.plotly_chart(charts.stok_harian_grafik(s, gelap), theme=None, width="stretch",
                            config={"displaylogo": False}, key="g_stok_harian")
        else:
            st.info("Data pergerakan stok belum cukup untuk produk ini.")
