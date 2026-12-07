import streamlit as st

from components import charts
from components.kpi_cards import tampilkan_kpi
from components.page_utils import kartu, mulai_halaman, panel
from components.styling import BIRU, HIJAU, KUNING, MERAH, ORANYE, TOSKA, UNGU

ctx = mulai_halaman("🛍️ Dashboard Penjualan", "Pantau pendapatan, transaksi, dan pola penjualan toko Anda.")
df, kini, gelap = ctx.df, ctx.kini, ctx.gelap

tampilkan_kpi([
    kartu(ctx, "💰", "Total Pendapatan", "pendapatan", UNGU),
    kartu(ctx, "🧾", "Total Transaksi", "transaksi", BIRU, "angka"),
    kartu(ctx, "📦", "Unit Terjual", "unit", KUNING, "angka"),
    kartu(ctx, "🛒", "Rata-rata Nilai Transaksi", "nilai_transaksi", TOSKA),
    kartu(ctx, "📅", "Rata-rata Pendapatan Harian", "harian", ORANYE),
    kartu(ctx, "📈", "Keuntungan Kotor", "kotor", HIJAU),
    kartu(ctx, "🏷️", "Total Modal", "modal", MERAH),
    kartu(ctx, "💎", "Keuntungan Bersih", "bersih", TOSKA),
], gelap)

# ---------------------------------------------------------------- tren
with st.container(key="panel_tren_pilih"):
    kiri, kanan = st.columns([3, 1], vertical_alignment="center")
    kiri.markdown("#### 📈 Tren Pendapatan")
    freq = kanan.segmented_control("Tampilan", ["Harian", "Mingguan", "Bulanan"], default="Harian",
                                   key="freq_tren", label_visibility="collapsed") or "Harian"
    st.plotly_chart(charts.tren_periode(df, ctx.mulai, ctx.selesai, freq, gelap), theme=None, width="stretch",
                    config={"displaylogo": False}, key="g_tren_pilih")

if ctx.df_lalu is not None and not ctx.df_lalu.empty:
    panel("banding", "🔁 Perbandingan dengan Periode Sebelumnya (kumulatif)",
          charts.tren_banding(df, ctx.df_lalu, ctx.mulai, ctx.selesai, ctx.m2, ctx.s2, gelap))
else:
    st.caption("Perbandingan periode sebelumnya tidak ditampilkan karena data belum mencakup periode pembanding.")

# ---------------------------------------------------------------- pola waktu
a, b = st.columns(2)
with a:
    panel("hari", "🗓️ Rata-rata Pendapatan per Hari dalam Seminggu", charts.per_hari_minggu(df, ctx.mulai, ctx.selesai, gelap))
with b:
    if ctx.info["ada_waktu"]:
        panel("heat", "⏰ Jam Sibuk (Hari × Jam)", charts.heatmap_hari_jam(df, gelap))
    else:
        with st.container(key="panel_heat_kosong"):
            st.markdown("#### ⏰ Jam Sibuk (Hari × Jam)")
            st.info("Data Anda tidak memiliki kolom waktu transaksi, jadi analisis jam sibuk belum tersedia.")

# ---------------------------------------------------------------- komposisi
a, b, c = st.columns(3)
with a:
    panel("kategori", "🍩 Pendapatan per Kategori", charts.donat(df, "Kategori Produk", gelap))
with b:
    panel("bayar", "💳 Metode Pembayaran", charts.donat(df, "Metode Pembayaran", gelap))
with c:
    panel("kasir", "🧑‍💼 Pendapatan per Kasir", charts.bar_kelompok(df, "Nama Kasir", gelap))

# ---------------------------------------------------------------- tabel transaksi
with st.container(key="panel_tabel"):
    st.markdown("#### 🧾 Daftar Transaksi")
    cari = st.text_input("Cari produk atau ID transaksi", placeholder="mis. Beras atau TRX-000123")
    t = df.sort_values(["Tanggal Transaksi", "Waktu Transaksi"], ascending=False)
    if cari:
        m = t["Nama Produk"].str.contains(cari, case=False, na=False) | t["ID Transaksi"].str.contains(cari, case=False, na=False)
        t = t[m]
    tampil = t[["ID Transaksi", "Tanggal Transaksi", "Waktu Transaksi", "Nama Produk", "Kategori Produk", "Jumlah Terjual",
                "Total Pendapatan", "Total Keuntungan", "Metode Pembayaran", "Nama Kasir"]]
    st.dataframe(tampil.head(1000), hide_index=True, width="stretch", height=360, column_config={
        "Tanggal Transaksi": st.column_config.DateColumn("Tanggal", format="DD/MM/YYYY"),
        "Total Pendapatan": st.column_config.NumberColumn("Pendapatan", format="Rp %d"),
        "Total Keuntungan": st.column_config.NumberColumn("Keuntungan", format="Rp %d"),
    })
    st.caption(f"Menampilkan {min(len(t), 1000):,} dari {len(t):,} baris sesuai filter.".replace(",", "."))
    st.download_button("⬇️ Unduh data terfilter (CSV)", t.to_csv(index=False).encode("utf-8-sig"),
                       "transaksi_terfilter.csv", "text/csv")
