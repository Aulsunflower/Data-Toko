import pandas as pd
import streamlit as st

from components import charts
from components.kpi_cards import tampilkan_kpi
from components.page_utils import kartu_bebas, mulai_halaman, panel
from components.styling import BIRU, HIJAU, TOSKA, UNGU
from utils.analytics import HARI
from utils.calculations import perubahan, rupiah
from utils.forecasting import prakiraan, prakiraan_produk, seri_harian, uji_mundur

ctx = mulai_halaman("🔮 Prediksi Penjualan", "Perkiraan pendapatan dan kebutuhan stok untuk periode ke depan.", butuh_data=False)
gelap = ctx.gelap

riwayat = seri_harian(ctx.tanpa_tanggal, ctx.selesai)
if len(riwayat) < 14:
    st.warning("Prediksi membutuhkan minimal 14 hari data sampai tanggal akhir yang dipilih. "
               "Pilih tanggal akhir yang lebih baru atau unggah data yang lebih panjang.")
    st.stop()

with st.container(key="panel_param"):
    c1, c2, c3 = st.columns(3)
    horizon = c1.selectbox("Prediksi ke depan", [7, 14, 30, 60, 90], index=2, format_func=lambda h: f"{h} hari", key="horizon")
    jendela = c2.selectbox("Data yang dipelajari", [30, 60, 90, 180, 365], index=2, format_func=lambda h: f"{h} hari terakhir", key="jendela",
                           help="Jendela lebih pendek lebih cepat menangkap perubahan, jendela lebih panjang lebih stabil.")
    tambahan = c3.slider("Skenario tambahan (%)", -30, 30, 0, key="skenario",
                         help="Simulasi: tambahkan kenaikan/penurunan di atas prakiraan, misalnya karena promosi.")

ramal = prakiraan(riwayat, horizon, jendela, tambahan)
total_ramal = float(ramal["Perkiraan"].sum())
pembanding = riwayat.iloc[-horizon:]
total_lalu = float(pembanding.sum()) if len(pembanding) == horizon else None
semua_df = ctx.tanpa_tanggal[ctx.tanpa_tanggal["Tanggal Transaksi"] <= ctx.selesai]
r30 = semua_df[semua_df["Tanggal Transaksi"] > ctx.selesai - pd.Timedelta(days=30)]
margin = r30["Total Keuntungan"].sum() / r30["Total Pendapatan"].sum() if r30["Total Pendapatan"].sum() > 0 else 0
hari_puncak = ramal["Perkiraan"].idxmax()

tampilkan_kpi([
    kartu_bebas("🔮", f"Prakiraan Pendapatan {horizon} Hari", total_ramal, "rp", UNGU,
                f"Rentang {rupiah(ramal['Bawah'].sum())} – {rupiah(ramal['Atas'].sum())}"),
    kartu_bebas("📊", "Dibanding Periode Sama Sebelumnya", perubahan(total_ramal, total_lalu) if total_lalu else None, "persen", BIRU,
                f"Sebelumnya: {rupiah(total_lalu)}" if total_lalu else "Data tidak cukup",
                perubahan(total_ramal, total_lalu) if total_lalu else None),
    kartu_bebas("📅", "Rata-rata per Hari", total_ramal / horizon, "rp", TOSKA, f"Saat ini: {rupiah(riwayat.iloc[-30:].mean())}/hari (30 hari)"),
    kartu_bebas("💎", "Perkiraan Keuntungan Kotor", total_ramal * margin, "rp", HIJAU, f"Margin 30 hari terakhir {margin * 100:.1f}%".replace(".", ",")),
], gelap)

panel("ramal", "📈 Aktual dan Prakiraan Pendapatan Harian", charts.grafik_prakiraan(riwayat, ramal, gelap))
st.caption(f"Puncak penjualan diperkirakan pada **{HARI[hari_puncak.dayofweek]}, {hari_puncak:%d/%m/%Y}** "
           f"({rupiah(ramal['Perkiraan'].max())}). Area oranye adalah rentang perkiraan sekitar 80%; semakin jauh ke depan, "
           "semakin lebar ketidakpastiannya.")

# ---------------------------------------------------------------- tabel per minggu
a, b = st.columns([3, 2])
with a:
    with st.container(key="panel_mingguan"):
        st.markdown("#### 🗓️ Prakiraan per Minggu")
        w = ramal.resample("W-SUN").agg({"Perkiraan": "sum", "Bawah": "sum", "Atas": "sum"})
        w.index = [f"{(i - pd.Timedelta(days=6)).strftime('%d/%m')} – {i:%d/%m/%y}" for i in w.index]
        w.index.name = "Minggu"
        st.dataframe(w, width="stretch", column_config={k: st.column_config.NumberColumn(format="Rp %d") for k in w.columns})
        st.caption("Minggu pertama dan terakhir bisa lebih pendek dari 7 hari.")
with b:
    with st.container(key="panel_pola"):
        st.markdown("#### 📆 Pola Hari dalam Seminggu")
        pola = ramal["Perkiraan"].groupby(ramal.index.dayofweek).mean().reindex(range(7))
        pola.index = HARI
        st.dataframe(pola.rename("Rata-rata per hari"), width="stretch",
                     column_config={"Rata-rata per hari": st.column_config.NumberColumn(format="Rp %d")})

# ---------------------------------------------------------------- kebutuhan produk
with st.container(key="panel_kebutuhan"):
    st.markdown(f"#### 📦 Perkiraan Kebutuhan Produk {horizon} Hari ke Depan")
    kp = prakiraan_produk(ctx.tanpa_tanggal, ctx.selesai, horizon) if True else None
    if kp.empty:
        st.info("Tidak ada data produk.")
    else:
        kp = kp.assign(**{"Perkiraan Unit": (kp["Perkiraan Unit"] * (1 + tambahan / 100)).round(),
                          "Faktor Tren": kp["Faktor Tren"]})
        if ctx.info["ada_stok"]:
            kp["Kekurangan"] = (kp["Perkiraan Unit"] - kp["Stok Saat Ini"]).clip(lower=0).where(kp["Stok Saat Ini"].notna())
        else:
            kp = kp.drop(columns=["Stok Saat Ini", "Kekurangan"])
        st.dataframe(kp, width="stretch", height=380, column_config={
            "Laju Kini/Hari": st.column_config.NumberColumn(format="%.1f"),
            "Faktor Tren": st.column_config.NumberColumn(format="%.2f×", help="Perbandingan laju dua minggu terakhir dengan dua minggu sebelumnya (dibatasi 0,7–1,3)"),
            "Perkiraan Unit": st.column_config.NumberColumn(format="%d"),
            "Stok Saat Ini": st.column_config.NumberColumn(format="%d"),
            "Kekurangan": st.column_config.NumberColumn(format="%d", help="Unit yang perlu ditambah agar stok mencukupi sampai akhir periode")})
        if ctx.info["ada_stok"]:
            kurang = kp[kp["Kekurangan"] > 0]
            if len(kurang):
                nama = ", ".join(f"<b>{n}</b> (+{r['Kekurangan']:.0f})" for n, r in kurang.sort_values("Kekurangan", ascending=False).head(4).iterrows())
                st.html(f'<div class="insight awas">⚠️ Stok saat ini tidak cukup untuk {len(kurang)} produk selama {horizon} hari: {nama}.</div>')
            else:
                st.html(f'<div class="insight baik">✅ Stok saat ini diperkirakan mencukupi semua produk selama {horizon} hari.</div>')
        st.download_button("⬇️ Unduh prakiraan (CSV)", ramal.reset_index(names="Tanggal").to_csv(index=False).encode("utf-8-sig"),
                           "prakiraan_pendapatan.csv", "text/csv")

# ---------------------------------------------------------------- akurasi
with st.expander("🧪 Seberapa akurat model ini? (uji mundur 14 hari)"):
    u = uji_mundur(riwayat, jendela, 14)
    if u is None:
        st.info("Data belum cukup untuk uji mundur (butuh minimal 28 hari).")
    else:
        m1, m2, m3 = st.columns(3)
        m1.metric("Galat harian rata-rata (MAPE)", f"{u['mape']:.1f}%".replace(".", ","))
        m2.metric("MAPE metode naif", f"{u['mape_naif']:.1f}%".replace(".", ","), help="Naif = rata-rata 7 hari terakhir")
        m3.metric("Galat total 14 hari", f"{u['galat_total']:+.1f}%".replace(".", ","))
        uji = riwayat.iloc[-14:]
        ramal_uji = prakiraan(riwayat.iloc[:-14], 14, jendela)
        st.plotly_chart(charts.grafik_uji(uji, ramal_uji, gelap), theme=None, width="stretch",
                        config={"displaylogo": False}, key="g_uji")
        st.caption("Model dilatih tanpa 14 hari terakhir lalu dibandingkan dengan kenyataan. "
                   + ("Model lebih baik daripada metode naif." if u["mape"] < u["mape_naif"]
                      else "Pada data ini model belum lebih baik dari metode naif; perlakukan prakiraan sebagai gambaran kasar."))

st.caption("ℹ️ Metode: tren linear teredam × pola musiman hari dalam seminggu, dilatih dari data historis. "
           "Ini perkiraan statistik, bukan jaminan; faktor luar seperti hari raya, promosi, atau perubahan harga tidak diketahui model.")
