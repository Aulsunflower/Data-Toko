import streamlit as st

from components import charts
from components.kpi_cards import tampilkan_kpi
from components.page_utils import kartu, kartu_bebas, mulai_halaman, panel
from components.styling import BIRU, HIJAU, MERAH, ORANYE, TOSKA, UNGU
from utils.analytics import HARI_BULAN, profit_bulanan, tabel_kategori, tabel_produk, titik_impas
from utils.calculations import perubahan, rupiah


def d1(x):
    return f"{x:.1f}".replace(".", ",")


ctx = mulai_halaman("💹 Analisis Keuntungan", "Lihat dari mana keuntungan datang dan di mana margin bocor.")
df, kini, lalu, gelap, biaya_bulanan = ctx.df, ctx.kini, ctx.lalu, ctx.gelap, ctx.opsi["biaya"]

if not ctx.info["ada_modal"]:
    st.warning("Data Anda tidak memiliki data modal (Harga Beli / Total Modal), sehingga keuntungan sama dengan pendapatan. "
               "Lengkapi kolom modal lewat menu **Unggah Data** agar analisis ini akurat.")

margin_kotor = kini["kotor"] / kini["pendapatan"] * 100 if kini["pendapatan"] > 0 else 0
margin_lalu = lalu["kotor"] / lalu["pendapatan"] * 100 if lalu and lalu["pendapatan"] > 0 else None
biaya_periode = biaya_bulanan * ctx.hari / HARI_BULAN if biaya_bulanan > 0 else None
margin_bersih = kini["bersih"] / kini["pendapatan"] * 100 if kini["bersih"] is not None and kini["pendapatan"] > 0 else None

tampilkan_kpi([
    kartu(ctx, "📈", "Keuntungan Kotor", "kotor", HIJAU),
    kartu(ctx, "💎", "Keuntungan Bersih", "bersih", TOSKA),
    kartu_bebas("📊", "Margin Kotor", margin_kotor, "pct", UNGU,
                f"Sebelumnya: {d1(margin_lalu)}%" if margin_lalu is not None else "Periode sebelumnya tidak tersedia",
                (margin_kotor - margin_lalu) if margin_lalu is not None else None),
    kartu_bebas("🧮", "Margin Bersih", margin_bersih, "pct", BIRU,
                "Setelah biaya operasional" if margin_bersih is not None else "Isi biaya operasional di sidebar"),
    kartu(ctx, "🏷️", "Total Modal", "modal", ORANYE),
    kartu_bebas("🏢", "Biaya Operasional (periode ini)", biaya_periode, "rp", MERAH,
                f"Rp {biaya_bulanan:,.0f}/bulan, diprorata harian".replace(",", ".") if biaya_periode else "Belum diisi di sidebar"),
    kartu_bebas("⚖️", "Titik Impas (pendapatan)", titik_impas(kini["pendapatan"], kini["kotor"], biaya_periode) if biaya_periode else None,
                "rp", ORANYE, "Pendapatan minimum penutup biaya" if biaya_periode else "Isi biaya operasional di sidebar"),
    kartu_bebas("🧾", "Keuntungan per Transaksi", kini["kotor"] / kini["transaksi"] if kini["transaksi"] else 0, "rp", HIJAU,
                "Rata-rata keuntungan kotor"),
], gelap)

if biaya_periode is None:
    st.info("💡 Isi **Biaya operasional per bulan** di sidebar (sewa, listrik, gaji, dll.) untuk melihat keuntungan bersih, "
            "margin bersih, dan titik impas.")
else:
    imp = titik_impas(kini["pendapatan"], kini["kotor"], biaya_periode)
    if imp is None:
        st.html('<div class="insight buruk">⚠️ Margin kotor nol atau negatif, sehingga biaya operasional tidak mungkin tertutup.</div>')
    elif kini["pendapatan"] >= imp:
        st.html(f'<div class="insight baik">✅ Pendapatan periode ini ({rupiah(kini["pendapatan"])}) melampaui titik impas '
                f'({rupiah(imp)}) sebesar <b>{rupiah(kini["pendapatan"] - imp)}</b>.</div>')
    else:
        st.html(f'<div class="insight buruk">🔻 Pendapatan periode ini ({rupiah(kini["pendapatan"])}) masih di bawah titik impas '
                f'({rupiah(imp)}). Kekurangan <b>{rupiah(imp - kini["pendapatan"])}</b> agar biaya operasional tertutup.</div>')

a, b = st.columns(2)
with a:
    panel("waterfall", "🌊 Dari Pendapatan ke Keuntungan", charts.waterfall(kini["pendapatan"], kini["modal"], biaya_periode, gelap))
with b:
    m = profit_bulanan(df, biaya_bulanan, ctx.f, ctx.mulai, ctx.selesai)
    panel("profit_bulan", "📅 Keuntungan dan Margin per Bulan", charts.profit_bulanan_grafik(m, gelap))
    if biaya_bulanan > 0:
        st.caption("Biaya operasional diprorata per hari (30,44 hari per bulan).")

tp = tabel_produk(df)
kat = tabel_kategori(df)
a, b = st.columns(2)
with a:
    panel("untung_produk", "🏆 Penyumbang Keuntungan Terbesar", charts.bar_produk(tp, "Keuntungan", min(10, len(tp)), False, gelap))
with b:
    panel("margin_kat", "🧺 Margin Kotor per Kategori", charts.margin_kategori(kat, gelap))

# ---------------------------------------------------------------- margin produk
with st.container(key="panel_margin_produk"):
    st.markdown("#### 🔎 Produk dengan Margin Terendah dan Tertinggi")
    ambang = st.slider("Tandai produk dengan margin di bawah (%)", 0, 40, 10, key="ambang_margin")
    c1, c2 = st.columns(2)
    cfg = {"Margin (%)": st.column_config.NumberColumn(format="%.1f%%"),
           "Pendapatan": st.column_config.NumberColumn(format="Rp %d"),
           "Keuntungan": st.column_config.NumberColumn(format="Rp %d"),
           "Unit": st.column_config.NumberColumn(format="%d")}
    kolom = ["Kategori", "Unit", "Pendapatan", "Keuntungan", "Margin (%)"]
    c1.markdown("**Margin terendah**")
    c1.dataframe(tp.sort_values("Margin (%)")[kolom].head(8), width="stretch", column_config=cfg)
    c2.markdown("**Margin tertinggi**")
    c2.dataframe(tp.sort_values("Margin (%)", ascending=False)[kolom].head(8), width="stretch", column_config=cfg)
    rendah = tp[tp["Margin (%)"] < ambang]
    if len(rendah) and ctx.info["ada_modal"]:
        st.html(f'<div class="insight awas">⚠️ <b>{len(rendah)} produk</b> bermargin di bawah {ambang}%, di antaranya '
                f'{", ".join(rendah.sort_values("Pendapatan", ascending=False).head(3).index)}. '
                f'Pertimbangkan menaikkan harga jual atau mencari pemasok yang lebih murah.</div>')

# ---------------------------------------------------------------- simulasi
with st.container(key="panel_simulasi"):
    st.markdown("#### 🧪 Simulasi: Bagaimana Jika Harga Jual Naik?")
    st.caption("Perkiraan sederhana dengan asumsi jumlah terjual tetap. Pada kenyataannya kenaikan harga dapat menurunkan penjualan.")
    naik = st.slider("Kenaikan harga jual (%)", 0.0, 15.0, 3.0, 0.5, key="sim_harga")
    tambahan = kini["pendapatan"] * naik / 100
    baru_kotor = kini["kotor"] + tambahan
    s1, s2, s3 = st.columns(3)
    s1.metric("Tambahan pendapatan", rupiah(tambahan))
    s2.metric("Keuntungan kotor baru", rupiah(baru_kotor), f"{perubahan(baru_kotor, kini['kotor']) or 0:+.1f}%".replace(".", ","))
    if kini["bersih"] is not None:
        s3.metric("Keuntungan bersih baru", rupiah(kini["bersih"] + tambahan))
    else:
        s3.metric("Keuntungan bersih baru", "—", help="Isi biaya operasional di sidebar")
