import streamlit as st

from components import charts
from components.kpi_cards import tampilkan_kpi
from components.page_utils import kartu_bebas, mulai_halaman, panel
from components.styling import BIRU, HIJAU, ORANYE, UNGU
from utils.analytics import produk_tanpa_penjualan, tabel_kategori, tabel_produk

def d1(x):
    return f"{x:.1f}".replace(".", ",")


def angka(x):
    return f"{x:,.0f}".replace(",", ".")


ctx = mulai_halaman("📦 Analisis Produk", "Temukan produk andalan, produk lambat, dan peluang margin.")
df, gelap = ctx.df, ctx.gelap

t = tabel_produk(df)
kat = tabel_kategori(df)
terlaris = t["Unit"].idxmax()
pendapatan_top = t["Pendapatan"].idxmax()
untung_top = t["Keuntungan"].idxmax()
jumlah_a = int((t["Kelas ABC"] == "A").sum())

tampilkan_kpi([
    kartu_bebas("🏷️", "Produk Terjual", len(t), "angka", UNGU, f"{len(kat)} kategori"),
    kartu_bebas("🏆", "Terlaris (unit)", t.loc[terlaris, "Unit"], "angka", ORANYE, terlaris),
    kartu_bebas("💰", "Pendapatan Tertinggi", t.loc[pendapatan_top, "Pendapatan"], "rp", BIRU, pendapatan_top),
    kartu_bebas("💎", "Keuntungan Tertinggi", t.loc[untung_top, "Keuntungan"], "rp", HIJAU, untung_top),
], gelap)

# ---------------------------------------------------------------- peringkat
with st.container(key="panel_peringkat"):
    st.markdown("#### 🏅 Peringkat Produk")
    c1, c2, c3 = st.columns([2, 1, 2], vertical_alignment="bottom")
    metrik = c1.selectbox("Urutkan berdasarkan", ["Unit", "Pendapatan", "Keuntungan", "Margin (%)"], key="metrik_produk")
    n = c2.number_input("Tampilkan", 3, max(3, min(30, len(t))), min(10, max(3, len(t))), key="n_produk")
    arah = c3.segmented_control("Urutan", ["Tertinggi", "Terendah"], default="Tertinggi", key="arah_produk") or "Tertinggi"
    st.plotly_chart(charts.bar_produk(t, metrik, int(n), arah == "Terendah", gelap), theme=None, width="stretch",
                    config={"displaylogo": False}, key="g_peringkat")

# ---------------------------------------------------------------- pareto & sebar
a, b = st.columns(2)
with a:
    panel("pareto", "📐 Analisis ABC (Pareto) — 20 Produk Teratas", charts.pareto(t, gelap))
    st.caption(f"Kelas **A**: {jumlah_a} produk penyumbang ±80% pendapatan · **B**: ±15% berikutnya · **C**: sisanya. "
               "Prioritaskan ketersediaan stok untuk kelas A.")
with b:
    if len(t) >= 3:
        panel("sebar", "🎯 Volume vs Margin", charts.sebar_produk(t, gelap))
        st.caption("Garis putus-putus = median. Kanan-atas: bintang (laku dan untung). Kiri-atas: margin tinggi tapi kurang laku, "
                   "layak dipromosikan. Kanan-bawah: laku tapi margin tipis, pertimbangkan harga.")
    else:
        st.info("Diagram sebar membutuhkan minimal 3 produk.")

panel("treemap", "🗂️ Peta Kontribusi Pendapatan (Kategori → Produk)", charts.treemap_kategori(df, gelap))

# ---------------------------------------------------------------- tren produk
with st.container(key="panel_trenproduk"):
    st.markdown("#### 📈 Tren Produk")
    p1, p2 = st.columns([3, 1])
    default = list(t.head(3).index)
    pilih = p1.multiselect("Pilih produk (maks. 6)", list(t.index), default=default, max_selections=6, key="pilih_tren_produk")
    metrik_t = p2.selectbox("Metrik", ["Unit", "Pendapatan", "Keuntungan"], key="metrik_tren_produk")
    if pilih:
        st.plotly_chart(charts.tren_produk(df, pilih, metrik_t, gelap), theme=None, width="stretch",
                        config={"displaylogo": False}, key="g_trenproduk")
    else:
        st.info("Pilih minimal satu produk.")

# ---------------------------------------------------------------- tabel kategori & produk
with st.container(key="panel_tabel_kategori"):
    st.markdown("#### 🧺 Ringkasan per Kategori")
    st.dataframe(kat, width="stretch", column_config={
        "Unit": st.column_config.NumberColumn(format="%d"), "Pendapatan": st.column_config.NumberColumn(format="Rp %d"),
        "Modal": st.column_config.NumberColumn(format="Rp %d"), "Keuntungan": st.column_config.NumberColumn(format="Rp %d"),
        "Margin (%)": st.column_config.NumberColumn(format="%.1f%%")})

with st.container(key="panel_tabel_produk"):
    st.markdown("#### 📋 Tabel Lengkap Produk")
    st.dataframe(t, width="stretch", height=420, column_config={
        "Unit": st.column_config.NumberColumn(format="%d"), "Transaksi": st.column_config.NumberColumn(format="%d"),
        "Pendapatan": st.column_config.NumberColumn(format="Rp %d"), "Modal": st.column_config.NumberColumn(format="Rp %d"),
        "Keuntungan": st.column_config.NumberColumn(format="Rp %d"),
        "Margin (%)": st.column_config.NumberColumn(format="%.1f%%"),
        "Kontribusi (%)": st.column_config.NumberColumn(format="%.1f%%")})
    st.download_button("⬇️ Unduh tabel produk (CSV)", t.reset_index().to_csv(index=False).encode("utf-8-sig"),
                       "analisis_produk.csv", "text/csv")

# ---------------------------------------------------------------- rekomendasi
with st.container(key="panel_rekomendasi"):
    st.markdown("#### 💡 Rekomendasi Otomatis")
    margin_rendah = t[(t["Margin (%)"] < t["Margin (%)"].median() * 0.6) & (t["Kelas ABC"] == "A")]
    for nama, r in margin_rendah.head(3).iterrows():
        st.html(f'<div class="insight awas">⚠️ <b>{nama}</b> termasuk kelas A tetapi margin hanya <b>{d1(r["Margin (%)"])}%</b> '
                f'(median {d1(t["Margin (%)"].median())}%). Tinjau harga jual atau harga beli dari pemasok.</div>')
    potensi = t[(t["Margin (%)"] > t["Margin (%)"].quantile(.75)) & (t["Unit"] < t["Unit"].median())]
    for nama, r in potensi.head(3).iterrows():
        st.html(f'<div class="insight baik">🌱 <b>{nama}</b> bermargin tinggi ({d1(r["Margin (%)"])}%) tetapi baru terjual '
                f'{angka(r["Unit"])} unit. Cocok dipromosikan atau ditempatkan lebih menonjol.</div>')
    c_kelas = t[t["Kelas ABC"] == "C"]
    if len(c_kelas):
        st.html(f'<div class="insight">📉 <b>{len(c_kelas)} produk kelas C</b> hanya menyumbang '
                f'{d1(c_kelas["Kontribusi (%)"].sum())}% pendapatan. Hindari stok berlebih pada produk-produk ini.</div>')
    if margin_rendah.empty and potensi.empty and c_kelas.empty:
        st.caption("Belum ada rekomendasi khusus untuk periode ini.")

    tak = produk_tanpa_penjualan(ctx.tanpa_tanggal, df)
    if not tak.empty:
        st.markdown(f"**Produk tanpa penjualan pada periode ini ({len(tak)})**")
        st.dataframe(tak, width="stretch", column_config={
            "Terakhir Terjual": st.column_config.DateColumn(format="DD/MM/YYYY"),
            "Total Unit Pernah Terjual": st.column_config.NumberColumn(format="%d")})
