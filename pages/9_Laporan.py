import streamlit as st

from components.page_utils import mulai_halaman
from utils import report_generator as rg
from utils.calculations import rupiah

ctx = mulai_halaman("📑 Laporan", "Buat laporan siap bagikan dalam format PDF, Excel, atau HTML.")

with st.container(key="panel_pengaturan_laporan"):
    st.markdown("#### 🛠️ Pengaturan Laporan")
    c1, c2 = st.columns([1, 2])
    nama_toko = c1.text_input("Nama toko / judul", value="Laporan Penjualan Toko", key="nama_toko")
    bagian = c2.multiselect("Bagian yang dimuat", rg.BAGIAN, default=rg.BAGIAN, key="bagian_laporan")
    if not bagian:
        st.warning("Pilih minimal satu bagian laporan.")
        st.stop()

periode = f"Periode {ctx.mulai:%d/%m/%Y} - {ctx.selesai:%d/%m/%Y} | {st.session_state.get('sumber', 'Data demo')}"
f = ctx.f
filter_aktif = [f"{k}: {', '.join(map(str, v))}" for k, v in f.items() if v]
if filter_aktif:
    periode += " | Filter: " + "; ".join(filter_aktif)
tanda = (nama_toko, periode, tuple(bagian), ctx.opsi["biaya"], len(ctx.df), float(ctx.df["Total Pendapatan"].sum()))

with st.container(key="panel_pratinjau"):
    st.markdown("#### 👀 Pratinjau Isi")
    k = ctx.kini
    a, b, c, d = st.columns(4)
    a.metric("Pendapatan", rupiah(k["pendapatan"]))
    b.metric("Keuntungan kotor", rupiah(k["kotor"]))
    c.metric("Transaksi", f"{k['transaksi']:,}".replace(",", "."))
    d.metric("Produk terjual", ctx.df["Nama Produk"].nunique())
    st.caption("Laporan memakai rentang tanggal dan filter yang aktif di sidebar.")

if st.button("📄 Buat laporan", type="primary"):
    with st.spinner("Menyusun laporan..."):
        data = rg.kumpulkan(ctx.tanpa_tanggal, ctx.df, ctx.kini, ctx.lalu, ctx.mulai, ctx.selesai, ctx.f, ctx.opsi["biaya"])
        hasil = {"tanda": tanda, "excel": rg.buat_excel(data, ctx.df, nama_toko, periode),
                 "html": rg.buat_html(data, nama_toko, periode, bagian)}
        try:
            hasil["pdf"] = rg.buat_pdf(data, nama_toko, periode, bagian)
        except ImportError:
            hasil["pdf"] = None
    st.session_state.laporan_siap = hasil

siap = st.session_state.get("laporan_siap")
if siap:
    if siap["tanda"] != tanda:
        st.warning("Pengaturan atau filter berubah sejak laporan dibuat. Tekan **Buat laporan** lagi agar isinya sesuai.")
    st.success("Laporan siap diunduh:")
    nama = nama_toko.strip().replace(" ", "_") or "laporan"
    c1, c2, c3, c4 = st.columns(4)
    if siap.get("pdf"):
        c1.download_button("⬇️ PDF", siap["pdf"], f"{nama}.pdf", "application/pdf", width="stretch")
    else:
        c1.button("PDF (butuh fpdf2)", disabled=True, width="stretch", help="Jalankan: pip install fpdf2")
    c2.download_button("⬇️ Excel", siap["excel"], f"{nama}.xlsx",
                       "application/vnd.openxmlformats-officedocument.spreadsheetml.sheet", width="stretch")
    c3.download_button("⬇️ HTML (cetak)", siap["html"], f"{nama}.html", "text/html", width="stretch")
    c4.download_button("⬇️ Data CSV", ctx.df.to_csv(index=False).encode("utf-8-sig"), f"{nama}_data.csv", "text/csv", width="stretch")
    with st.expander("Pratinjau laporan HTML"):
        st.iframe(siap["html"].decode("utf-8"), height=700)
