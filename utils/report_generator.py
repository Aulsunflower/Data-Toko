"""Pembuat laporan: PDF (fpdf2), Excel (openpyxl via pandas), dan HTML yang siap dicetak."""
import re
from datetime import datetime
from html import escape
from io import BytesIO

import pandas as pd

from utils.analytics import analisis_stok, profit_bulanan, tabel_kategori, tabel_produk
from utils.calculations import insight_otomatis, perubahan, rupiah
from utils.forecasting import prakiraan, seri_harian

BAGIAN = ["Ringkasan & KPI", "Insight otomatis", "Produk teratas", "Kategori", "Tren bulanan", "Stok perlu perhatian", "Prakiraan 30 hari"]
BULAN = ["Jan", "Feb", "Mar", "Apr", "Mei", "Jun", "Jul", "Agu", "Sep", "Okt", "Nov", "Des"]


def _k1(x) -> str:
    return f"{x:.1f}".replace(".", ",")


def _bersih(s: str) -> str:
    return re.sub(r"</?b>", "", s)


def kumpulkan(semua, df, kini, lalu, mulai, selesai, filter_, biaya_bulanan) -> dict:
    """Hitung semua tabel laporan sekali, dipakai oleh PDF, Excel, dan HTML."""
    d = {"produk": tabel_produk(df), "kategori": tabel_kategori(df),
         "bulanan": profit_bulanan(df, biaya_bulanan, filter_, mulai, selesai),
         "insight": [_bersih(s) for _, s in insight_otomatis(df, kini, lalu)],
         "stok": analisis_stok(semua, selesai), "prakiraan": None}
    riw = seri_harian(semua, selesai)
    if len(riw) >= 14:
        d["prakiraan"] = (prakiraan(riw, 30), float(riw.iloc[-30:].sum()))
    s = d["stok"]
    d["stok_perhatian"] = s[s["Status"].isin(["Habis", "Kritis", "Menipis"])] if not s.empty else s
    kpi = [("Total Pendapatan", rupiah(kini["pendapatan"]), lalu and perubahan(kini["pendapatan"], lalu["pendapatan"])),
           ("Total Modal", rupiah(kini["modal"]), None),
           ("Keuntungan Kotor", rupiah(kini["kotor"]), lalu and perubahan(kini["kotor"], lalu["kotor"])),
           ("Keuntungan Bersih", rupiah(kini["bersih"]) if kini["bersih"] is not None else "Biaya operasional belum diisi", None),
           ("Total Transaksi", f"{kini['transaksi']:,}".replace(",", "."), lalu and perubahan(kini["transaksi"], lalu["transaksi"])),
           ("Unit Terjual", f"{kini['unit']:,}".replace(",", "."), lalu and perubahan(kini["unit"], lalu["unit"])),
           ("Rata-rata Pendapatan Harian", rupiah(kini["harian"]), None),
           ("Rata-rata Nilai Transaksi", rupiah(kini["nilai_transaksi"]), None)]
    d["kpi"] = kpi
    return d


def _label_bulan(p):
    return f"{BULAN[p.month - 1]} {p.year}"


# ------------------------------------------------------------------ Excel

def buat_excel(d: dict, df: pd.DataFrame, judul: str, periode: str) -> bytes:
    buf = BytesIO()
    with pd.ExcelWriter(buf, engine="openpyxl") as xw:
        ring = pd.DataFrame([(k, v, (f"{p:+.1f}%".replace(".", ",") if p is not None else "")) for k, v, p in d["kpi"]],
                            columns=["Indikator", "Nilai", "Perubahan vs periode sebelumnya"])
        ring.to_excel(xw, sheet_name="Ringkasan", index=False, startrow=3)
        xw.sheets["Ringkasan"]["A1"] = judul
        xw.sheets["Ringkasan"]["A2"] = periode
        pd.DataFrame({"Insight": d["insight"]}).to_excel(xw, sheet_name="Insight", index=False)
        d["produk"].reset_index().to_excel(xw, sheet_name="Produk", index=False)
        d["kategori"].reset_index().to_excel(xw, sheet_name="Kategori", index=False)
        b = d["bulanan"].copy()
        b.index = [_label_bulan(p) for p in b.index]
        b.reset_index(names="Bulan").to_excel(xw, sheet_name="Bulanan", index=False)
        if not d["stok"].empty:
            s = d["stok"].replace([float("inf")], None).reset_index()
            s.to_excel(xw, sheet_name="Stok", index=False)
        if d["prakiraan"]:
            d["prakiraan"][0].reset_index(names="Tanggal").to_excel(xw, sheet_name="Prakiraan 30 Hari", index=False)
        df.head(100_000).to_excel(xw, sheet_name="Transaksi", index=False)
        for ws in xw.book.worksheets:
            for kol in ws.columns:
                lebar = max((len(str(c.value)) for c in kol[:200] if c.value is not None), default=8)
                ws.column_dimensions[kol[0].column_letter].width = min(max(lebar + 2, 10), 48)
            ws.freeze_panes = "A5" if ws.title == "Ringkasan" else "A2"
    return buf.getvalue()


# ------------------------------------------------------------------ HTML

def buat_html(d: dict, judul: str, periode: str, bagian: list) -> bytes:
    def tabel(df, kolom_rp=(), kolom_persen=(), kolom_angka=()):
        h = "<table><thead><tr><th>" + escape(df.index.name or "") + "</th>" + "".join(f"<th>{escape(str(c))}</th>" for c in df.columns) + "</tr></thead><tbody>"
        for i, r in df.iterrows():
            h += f"<tr><td>{escape(str(i))}</td>"
            for c in df.columns:
                v = r[c]
                if c in kolom_rp:
                    v = rupiah(v)
                elif c in kolom_persen:
                    v = f"{v:.1f}%".replace(".", ",")
                elif c in kolom_angka:
                    v = f"{v:,.0f}".replace(",", ".")
                h += f"<td>{escape(str(v))}</td>"
            h += "</tr>"
        return h + "</tbody></table>"

    isi = ""
    if "Ringkasan & KPI" in bagian:
        isi += '<h2>Ringkasan</h2><div class="kpi">'
        for k, v, p in d["kpi"]:
            badge = f'<span class="{"naik" if p >= 0 else "turun"}">{"▲" if p >= 0 else "▼"} {abs(p):.1f}%</span>'.replace(".", ",") if p is not None else ""
            isi += f'<div><small>{escape(k)}</small><b>{escape(v)}</b>{badge}</div>'
        isi += "</div>"
    if "Insight otomatis" in bagian:
        isi += "<h2>Insight</h2><ul>" + "".join(f"<li>{escape(s)}</li>" for s in d["insight"]) + "</ul>"
    if "Produk teratas" in bagian:
        t = d["produk"].head(10)[["Kategori", "Unit", "Pendapatan", "Keuntungan", "Margin (%)", "Kelas ABC"]]
        isi += "<h2>10 Produk Teratas (berdasarkan pendapatan)</h2>" + tabel(t, ("Pendapatan", "Keuntungan"), ("Margin (%)",), ("Unit",))
    if "Kategori" in bagian:
        isi += "<h2>Kategori</h2>" + tabel(d["kategori"][["Unit", "Pendapatan", "Keuntungan", "Margin (%)"]], ("Pendapatan", "Keuntungan"), ("Margin (%)",), ("Unit",))
    if "Tren bulanan" in bagian:
        m = d["bulanan"]
        mx = max(m["Pendapatan"].max(), 1)
        isi += "<h2>Tren Bulanan</h2>"
        for p, r in m.iterrows():
            isi += (f'<div class="bar"><span>{_label_bulan(p)}</span><i style="width:{r["Pendapatan"] / mx * 60:.1f}%"></i>'
                    f'<em>{rupiah(r["Pendapatan"])} · margin {_k1(r["Margin Kotor (%)"])}%</em></div>')
    if "Stok perlu perhatian" in bagian:
        s = d["stok_perhatian"]
        isi += "<h2>Stok Perlu Perhatian</h2>"
        if len(s):
            s2 = s[["Stok", "Sisa Hari", "Status", "Saran Restock (unit)"]].copy()
            s2["Sisa Hari"] = s2["Sisa Hari"].round(1)
            isi += tabel(s2, (), (), ("Stok", "Saran Restock (unit)"))
        else:
            isi += "<p>Tidak ada produk yang diperkirakan habis dalam 7 hari, atau data stok tidak tersedia.</p>"
    if "Prakiraan 30 hari" in bagian and d["prakiraan"]:
        r, lalu30 = d["prakiraan"]
        isi += (f"<h2>Prakiraan 30 Hari</h2><p>Perkiraan pendapatan <b>{rupiah(r['Perkiraan'].sum())}</b> "
                f"(rentang {rupiah(r['Bawah'].sum())} – {rupiah(r['Atas'].sum())}); 30 hari terakhir {rupiah(lalu30)}. "
                "Ini perkiraan statistik, bukan jaminan.</p>")
    html = f"""<!doctype html><html lang="id"><meta charset="utf-8"><title>{escape(judul)}</title>
<style>body{{font-family:Segoe UI,Arial,sans-serif;max-width:900px;margin:30px auto;padding:0 18px;color:#232538}}
h1{{color:#7952B3;margin-bottom:0}} h2{{border-bottom:2px solid #7952B3;padding-bottom:4px;margin-top:30px}}
.kpi{{display:grid;grid-template-columns:repeat(2,1fr);gap:10px}} .kpi div{{border:1px solid #ddd;border-radius:10px;padding:10px}}
.kpi small{{display:block;color:#6B6F85}} .kpi b{{font-size:18px}} .naik{{color:#1f9d6a;margin-left:8px}} .turun{{color:#e04b48;margin-left:8px}}
table{{border-collapse:collapse;width:100%;font-size:13px}} th,td{{border-bottom:1px solid #e3e3ea;padding:5px 8px;text-align:left}} th{{background:#f1ecf8}}
.bar{{display:flex;align-items:center;gap:8px;margin:4px 0;font-size:13px}} .bar span{{width:70px}} .bar i{{height:14px;background:#7952B3;border-radius:7px;display:block}}
@media print{{body{{margin:0}} h2{{break-after:avoid}} table,.kpi div{{break-inside:avoid}}}}</style>
<h1>{escape(judul)}</h1><p>{escape(periode)}<br><small>Dibuat {datetime.now():%d/%m/%Y %H:%M} dengan DataKita AI. Gunakan Cetak (Ctrl+P) untuk menyimpan sebagai PDF.</small></p>{isi}</html>"""
    return html.encode("utf-8")


# ------------------------------------------------------------------ PDF

def _t(s) -> str:
    """fpdf2 dengan font bawaan hanya mendukung Latin-1."""
    s = str(s).replace("–", "-").replace("—", "-").replace("→", "->").replace("▲", "+").replace("▼", "-").replace("·", "-")
    return s.encode("latin-1", "replace").decode("latin-1")


def buat_pdf(d: dict, judul: str, periode: str, bagian: list) -> bytes:
    from fpdf import FPDF

    pdf = FPDF(format="A4")
    pdf.set_auto_page_break(True, 16)
    pdf.add_page()
    ungu = (121, 82, 179)
    lebar = pdf.w - pdf.l_margin - pdf.r_margin

    def judul_bagian(t):
        if pdf.get_y() > 245:
            pdf.add_page()
        pdf.ln(3)
        pdf.set_font("Helvetica", "B", 13)
        pdf.set_text_color(*ungu)
        pdf.cell(0, 8, _t(t), new_x="LMARGIN", new_y="NEXT")
        pdf.set_draw_color(*ungu)
        pdf.line(pdf.l_margin, pdf.get_y(), pdf.w - pdf.r_margin, pdf.get_y())
        pdf.ln(2)
        pdf.set_text_color(35, 37, 56)

    def tabel(kolom, baris, lebar_kolom):
        pdf.set_font("Helvetica", "B", 8.5)
        pdf.set_fill_color(241, 236, 248)
        for k, w in zip(kolom, lebar_kolom):
            pdf.cell(w, 6.5, _t(k), border=0, fill=True)
        pdf.ln()
        pdf.set_font("Helvetica", "", 8.5)
        for r in baris:
            if pdf.get_y() > 275:
                pdf.add_page()
            for v, w in zip(r, lebar_kolom):
                txt = _t(v)
                while pdf.get_string_width(txt) > w - 2 and len(txt) > 3:
                    txt = txt[:-2]
                pdf.cell(w, 6, txt, border="B")
            pdf.ln()

    pdf.set_font("Helvetica", "B", 20)
    pdf.set_text_color(*ungu)
    pdf.cell(0, 11, _t(judul), new_x="LMARGIN", new_y="NEXT")
    pdf.set_font("Helvetica", "", 10)
    pdf.set_text_color(107, 111, 133)
    pdf.cell(0, 6, _t(periode), new_x="LMARGIN", new_y="NEXT")
    pdf.cell(0, 6, _t(f"Dibuat {datetime.now():%d/%m/%Y %H:%M} dengan DataKita AI"), new_x="LMARGIN", new_y="NEXT")
    pdf.set_text_color(35, 37, 56)

    if "Ringkasan & KPI" in bagian:
        judul_bagian("Ringkasan")
        w = lebar / 2
        pdf.set_font("Helvetica", "", 9)
        for i in range(0, len(d["kpi"]), 2):
            y0 = pdf.get_y()
            for j, (k, v, p) in enumerate(d["kpi"][i:i + 2]):
                x = pdf.l_margin + j * w
                pdf.set_xy(x, y0)
                pdf.set_font("Helvetica", "", 8.5)
                pdf.set_text_color(107, 111, 133)
                pdf.cell(w - 3, 5, _t(k))
                pdf.set_xy(x, y0 + 5)
                pdf.set_font("Helvetica", "B", 12)
                pdf.set_text_color(35, 37, 56)
                tambah = f"  ({p:+.1f}%)".replace(".", ",") if p is not None else ""
                pdf.cell(w - 3, 7, _t(v + tambah))
            pdf.set_y(y0 + 14)
    if "Insight otomatis" in bagian:
        judul_bagian("Insight")
        pdf.set_font("Helvetica", "", 9.5)
        for s in d["insight"]:
            pdf.multi_cell(0, 5.5, _t("- " + s), new_x="LMARGIN", new_y="NEXT")
    if "Produk teratas" in bagian:
        judul_bagian("10 Produk Teratas (pendapatan)")
        t = d["produk"].head(10)
        tabel(["Produk", "Unit", "Pendapatan", "Keuntungan", "Margin", "ABC"],
              [(n, f"{r['Unit']:,.0f}".replace(",", "."), rupiah(r["Pendapatan"]), rupiah(r["Keuntungan"]),
                f"{r['Margin (%)']:.1f}%".replace(".", ","), r["Kelas ABC"]) for n, r in t.iterrows()],
              [62, 18, 36, 36, 20, 14])
    if "Kategori" in bagian:
        judul_bagian("Kategori")
        tabel(["Kategori", "Unit", "Pendapatan", "Keuntungan", "Margin"],
              [(n, f"{r['Unit']:,.0f}".replace(",", "."), rupiah(r["Pendapatan"]), rupiah(r["Keuntungan"]),
                f"{r['Margin (%)']:.1f}%".replace(".", ",")) for n, r in d["kategori"].iterrows()],
              [58, 20, 40, 40, 20])
    if "Tren bulanan" in bagian:
        judul_bagian("Tren Bulanan")
        m = d["bulanan"]
        mx = max(m["Pendapatan"].max(), 1)
        pdf.set_font("Helvetica", "", 8.5)
        for p, r in m.iterrows():
            if pdf.get_y() > 278:
                pdf.add_page()
            y = pdf.get_y()
            pdf.cell(20, 6, _t(_label_bulan(p)))
            pdf.set_fill_color(*ungu)
            pdf.rect(pdf.l_margin + 21, y + 1.2, max(r["Pendapatan"] / mx * 95, 0.5), 3.6, style="F")
            pdf.set_x(pdf.l_margin + 21 + 97)
            pdf.cell(0, 6, _t(f"{rupiah(r['Pendapatan'])}  (margin {_k1(r['Margin Kotor (%)'])}%)"))
            pdf.ln()
    if "Stok perlu perhatian" in bagian:
        judul_bagian("Stok Perlu Perhatian")
        s = d["stok_perhatian"]
        if len(s):
            tabel(["Produk", "Stok", "Sisa hari", "Status", "Saran restock"],
                  [(n, f"{r['Stok']:.0f}", f"{r['Sisa Hari']:.1f}".replace(".", ","), r["Status"], f"{r['Saran Restock (unit)']}") for n, r in s.head(25).iterrows()],
                  [66, 20, 24, 28, 36])
        else:
            pdf.set_font("Helvetica", "", 9.5)
            pdf.multi_cell(0, 5.5, _t("Tidak ada produk yang diperkirakan habis dalam 7 hari, atau data stok tidak tersedia."))
    if "Prakiraan 30 hari" in bagian and d["prakiraan"]:
        judul_bagian("Prakiraan 30 Hari")
        r, lalu30 = d["prakiraan"]
        pdf.set_font("Helvetica", "", 9.5)
        pdf.multi_cell(0, 5.5, _t(f"Perkiraan pendapatan {rupiah(r['Perkiraan'].sum())} (rentang {rupiah(r['Bawah'].sum())} - "
                                  f"{rupiah(r['Atas'].sum())}); 30 hari terakhir {rupiah(lalu30)}. "
                                  "Ini perkiraan statistik, bukan jaminan."), new_x="LMARGIN", new_y="NEXT")
    return bytes(pdf.output())
