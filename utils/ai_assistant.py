"""AI Data Analyst.

Alur: Pandas menghitung ringkasan -> hanya ringkasan teks (bukan baris transaksi mentah) dikirim ke
Gemini atau Groq. Tanpa API key, pertanyaan dijawab oleh mesin aturan lokal berbasis Pandas.
"""
import os
import re
from pathlib import Path

import requests

from utils.analytics import HARI, analisis_stok, tabel_kategori, tabel_produk
from utils.calculations import insight_otomatis, perubahan, rupiah
from utils.forecasting import prakiraan, seri_harian

ROOT = Path(__file__).resolve().parent.parent
MODEL_GEMINI = os.environ.get("GEMINI_MODEL", "gemini-2.5-flash")
MODEL_GROQ = os.environ.get("GROQ_MODEL", "llama-3.3-70b-versatile")

SISTEM = (
    "Anda adalah AI Data Analyst untuk pemilik toko sembako/UMKM di Indonesia. Jawab dalam bahasa Indonesia yang "
    "sederhana, ringkas, dan praktis. Gunakan HANYA angka pada RINGKASAN DATA yang diberikan; jangan mengarang angka. "
    "Jika data tidak cukup untuk menjawab, katakan terus terang. Tulis rupiah sebagai 'Rp 1.250.000'. "
    "Akhiri dengan 1-3 saran tindakan yang konkret bila relevan."
)


# ------------------------------------------------------------------ API key

def _baca_env() -> dict:
    """Baca .env sederhana (tanpa dependensi tambahan)."""
    hasil = {}
    f = ROOT / ".env"
    if f.exists():
        for baris in f.read_text(encoding="utf-8").splitlines():
            if "=" in baris and not baris.strip().startswith("#"):
                k, v = baris.split("=", 1)
                hasil[k.strip()] = v.strip().strip('"').strip("'")
    return hasil


def ambil_kunci(nama: str, manual: str = "") -> str:
    if manual.strip():
        return manual.strip()
    if os.environ.get(nama):
        return os.environ[nama]
    try:
        import streamlit as st
        if nama in st.secrets:
            return str(st.secrets[nama])
    except Exception:  # noqa: BLE001 - secrets tidak tersedia
        pass
    return _baca_env().get(nama, "")


# ------------------------------------------------------------------ ringkasan untuk AI

def bangun_konteks(semua, df, kini, lalu, mulai, selesai, biaya_bulanan) -> str:
    """Ringkasan teks hasil hitung Pandas; inilah satu-satunya data yang dikirim ke AI."""
    t = tabel_produk(df)
    kat = tabel_kategori(df)
    b = [f"PERIODE: {mulai:%d/%m/%Y} sampai {selesai:%d/%m/%Y} ({(selesai - mulai).days + 1} hari)"]
    b.append(f"Pendapatan {rupiah(kini['pendapatan'])}; modal {rupiah(kini['modal'])}; keuntungan kotor {rupiah(kini['kotor'])} "
             f"(margin {kini['kotor'] / kini['pendapatan'] * 100:.1f}%)." if kini["pendapatan"] else "Tidak ada pendapatan.")
    if kini["bersih"] is not None:
        b.append(f"Biaya operasional diisi Rp {biaya_bulanan:,.0f}/bulan; keuntungan bersih {rupiah(kini['bersih'])}.".replace(",", "."))
    else:
        b.append("Biaya operasional belum diisi, keuntungan bersih tidak dapat dihitung.")
    b.append(f"Transaksi {kini['transaksi']}; unit terjual {kini['unit']}; rata-rata harian {rupiah(kini['harian'])}; "
             f"rata-rata nilai transaksi {rupiah(kini['nilai_transaksi'])}.")
    if lalu:
        b.append(f"PERIODE SEBELUMNYA (panjang sama): pendapatan {rupiah(lalu['pendapatan'])}, keuntungan kotor {rupiah(lalu['kotor'])}; "
                 f"perubahan pendapatan {perubahan(kini['pendapatan'], lalu['pendapatan']):+.1f}%.")
    b.append("\nTOP 10 PRODUK (unit | pendapatan | keuntungan | margin | kelas ABC):")
    for n, r in t.head(10).iterrows():
        b.append(f"- {n}: {r['Unit']:.0f} unit | {rupiah(r['Pendapatan'])} | {rupiah(r['Keuntungan'])} | {r['Margin (%)']:.1f}% | {r['Kelas ABC']}")
    if not t.empty:
        b.append("PRODUK UNIT TERENDAH (PALING SEDIKIT TERJUAL): " + "; ".join(
            f"{n} ({r['Unit']:.0f} unit, {rupiah(r['Pendapatan'])})" for n, r in t.nsmallest(5, "Unit").iterrows()))
        b.append("PRODUK PENDAPATAN TERENDAH: " + "; ".join(
            f"{n} ({rupiah(r['Pendapatan'])}, {r['Unit']:.0f} unit)" for n, r in t.nsmallest(5, "Pendapatan").iterrows()))
    if len(t) > 10:
        b.append("PRODUK MARGIN TERENDAH: " + "; ".join(f"{n} ({r['Margin (%)']:.1f}%)" for n, r in t.sort_values("Margin (%)").head(5).iterrows()))
    b.append("\nKATEGORI (pendapatan | margin):")
    for n, r in kat.iterrows():
        b.append(f"- {n}: {rupiah(r['Pendapatan'])} | {r['Margin (%)']:.1f}%")
    b.append("\nPENDAPATAN PER BULAN: " + "; ".join(
        f"{p} {rupiah(v)}" for p, v in df.groupby(df["Tanggal Transaksi"].dt.strftime("%Y-%m"))["Total Pendapatan"].sum().tail(12).items()))
    hr = df.groupby(df["Tanggal Transaksi"].dt.dayofweek)["Total Pendapatan"].sum()
    b.append("PENDAPATAN PER HARI: " + "; ".join(f"{HARI[i]} {rupiah(v)}" for i, v in hr.items()))
    for k in ("Metode Pembayaran", "Nama Kasir"):
        g = df.groupby(k)["Total Pendapatan"].sum().sort_values(ascending=False)
        b.append(f"{k.upper()}: " + "; ".join(f"{n} {v / g.sum() * 100:.0f}%" for n, v in g.items()))
    jam = df["Waktu Transaksi"].astype(str)
    ok = jam.str.match(r"^\d{1,2}:\d{2}")
    if ok.any():
        j = df[ok].groupby(jam[ok].str.split(":").str[0].astype(int))["Total Pendapatan"].sum()
        b.append(f"JAM TERSIBUK: {j.idxmax():02d}.00 ({rupiah(j.max())}); jam tersepi: {j.idxmin():02d}.00.")
    stok = analisis_stok(semua, selesai)
    if not stok.empty:
        gawat = stok[stok["Status"].isin(["Habis", "Kritis", "Menipis"])]
        b.append(f"\nSTOK: {len(gawat)} produk habis/kritis/menipis" + (": " + "; ".join(
            f"{n} (stok {r['Stok']:.0f}, sisa {r['Sisa Hari']:.1f} hari)" for n, r in gawat.head(8).iterrows()) if len(gawat) else "."))
        mati = stok[stok["Status"].isin(["Berlebih", "Tidak Bergerak"])]
        if len(mati):
            b.append(f"Stok berlebih/diam: {', '.join(mati.head(6).index)}; nilai tertahan {rupiah(mati['Nilai Persediaan'].sum())}.")
    riw = seri_harian(semua, selesai)
    if len(riw) >= 14:
        r = prakiraan(riw, 30)
        b.append(f"\nPRAKIRAAN 30 HARI KE DEPAN: pendapatan {rupiah(r['Perkiraan'].sum())} "
                 f"(30 hari terakhir: {rupiah(riw.iloc[-30:].sum())}).")
    return "\n".join(b)


# ------------------------------------------------------------------ pemanggilan model

class GalatAI(Exception):
    pass


def _gemini(kunci, pertanyaan, konteks, riwayat):
    url = f"https://generativelanguage.googleapis.com/v1beta/models/{MODEL_GEMINI}:generateContent"
    isi = [{"role": "user" if m["role"] == "user" else "model", "parts": [{"text": m["content"]}]} for m in riwayat[-6:]]
    isi.append({"role": "user", "parts": [{"text": f"RINGKASAN DATA:\n{konteks}\n\nPERTANYAAN: {pertanyaan}"}]})
    r = requests.post(url, headers={"x-goog-api-key": kunci, "Content-Type": "application/json"}, timeout=60,
                      json={"systemInstruction": {"parts": [{"text": SISTEM}]}, "contents": isi,
                            "generationConfig": {"temperature": 0.3, "maxOutputTokens": 1200}})
    if r.status_code != 200:
        raise GalatAI(f"Gemini menolak permintaan ({r.status_code}): {_pesan(r)}")
    try:
        return "".join(p.get("text", "") for p in r.json()["candidates"][0]["content"]["parts"]).strip()
    except (KeyError, IndexError, ValueError) as e:
        raise GalatAI("Gemini mengembalikan jawaban kosong atau diblokir.") from e


def _groq(kunci, pertanyaan, konteks, riwayat):
    pesan = [{"role": "system", "content": SISTEM}] + [{"role": m["role"], "content": m["content"]} for m in riwayat[-6:]]
    pesan.append({"role": "user", "content": f"RINGKASAN DATA:\n{konteks}\n\nPERTANYAAN: {pertanyaan}"})
    r = requests.post("https://api.groq.com/openai/v1/chat/completions", timeout=60,
                      headers={"Authorization": f"Bearer {kunci}", "Content-Type": "application/json"},
                      json={"model": MODEL_GROQ, "messages": pesan, "temperature": 0.3, "max_tokens": 1200})
    if r.status_code != 200:
        raise GalatAI(f"Groq menolak permintaan ({r.status_code}): {_pesan(r)}")
    try:
        return r.json()["choices"][0]["message"]["content"].strip()
    except (KeyError, IndexError, ValueError) as e:
        raise GalatAI("Groq mengembalikan jawaban kosong.") from e


def _pesan(r) -> str:
    try:
        return str(r.json().get("error", {}).get("message", r.text))[:200]
    except ValueError:
        return r.text[:200]


def tanya(penyedia: str, kunci: str, pertanyaan: str, konteks: str, riwayat: list) -> str:
    try:
        fungsi = _gemini if penyedia == "Gemini" else _groq
        return fungsi(kunci, pertanyaan, konteks, riwayat)
    except requests.RequestException as e:
        raise GalatAI(f"Tidak dapat terhubung ke layanan AI: {e.__class__.__name__}") from e


# ------------------------------------------------------------------ mesin aturan (tanpa API key)

def jawab_lokal(pertanyaan: str, semua, df, kini, lalu, selesai) -> str:
    """Jawaban berbasis aturan dari Pandas. Dipakai bila tidak ada API key atau panggilan AI gagal."""
    q = re.sub(r"\s+", " ", pertanyaan.lower().strip())
    t = tabel_produk(df)
    kat = tabel_kategori(df)

    def ada(*kata):
        return any(k in q for k in kata)

    def baris(seri_nilai, fmt):
        return "\n".join(f"{i}. **{n}** — {fmt(v)}" for i, (n, v) in enumerate(seri_nilai.items(), 1))

    def fmt_unit(v):
        return f"{v:,.0f} unit".replace(",", ".")

    if t.empty:
        return "Belum ada data produk yang cukup pada periode atau filter yang dipilih."

    if ada("stok", "restock", "habis", "persediaan", "kulakan"):
        s = analisis_stok(semua, selesai)
        if s.empty:
            return "Data Anda belum memiliki informasi stok, jadi saya tidak dapat menganalisis stok."
        g = s[s["Status"].isin(["Habis", "Kritis", "Menipis"])]
        if g.empty:
            return "✅ Tidak ada produk yang diperkirakan habis dalam 7 hari ke depan."
        return ("🚨 **Produk yang perlu segera diisi ulang:**\n" + "\n".join(
            f"- **{n}** — stok {r['Stok']:.0f} unit, sisa ±{r['Sisa Hari']:.1f} hari, saran beli {r['Saran Restock (unit)']} unit"
            for n, r in g.head(8).iterrows()))
    if ada("prediksi", "prakiraan", "ramal", "depan", "proyeksi", "forecast"):
        riw = seri_harian(semua, selesai)
        if len(riw) < 14:
            return "Data belum cukup (minimal 14 hari) untuk membuat prakiraan."
        r = prakiraan(riw, 30)
        lalu30 = riw.iloc[-30:].sum()
        return (f"🔮 Perkiraan pendapatan **30 hari ke depan: {rupiah(r['Perkiraan'].sum())}** "
                f"(rentang {rupiah(r['Bawah'].sum())} – {rupiah(r['Atas'].sum())}), "
                f"{perubahan(r['Perkiraan'].sum(), lalu30) or 0:+.1f}% dibanding 30 hari terakhir. "
                "Rincian ada di halaman Prediksi Penjualan.")
    if ada("margin", "untung", "laba", "profit", "keuntungan"):
        m = (f"💎 Keuntungan kotor **{rupiah(kini['kotor'])}** (margin {kini['kotor'] / kini['pendapatan'] * 100:.1f}%).\n\n"
             if kini["pendapatan"] else "")
        if kini["bersih"] is not None:
            m += f"Keuntungan bersih setelah biaya operasional: **{rupiah(kini['bersih'])}**.\n\n"
        else:
            m += "Isi biaya operasional di sidebar untuk melihat keuntungan bersih.\n\n"
        rendah = t[t["Kelas ABC"] == "A"].sort_values("Margin (%)").head(3)
        m += "**Produk penyumbang untung terbesar:**\n" + baris(t["Keuntungan"].nlargest(3), rupiah)
        if len(rendah):
            m += "\n\n⚠️ **Produk laris tapi margin rendah:** " + ", ".join(f"{n} ({r['Margin (%)']:.1f}%)" for n, r in rendah.iterrows())
        return m

    # Cek kondisi "tidak laris / kurang laris / paling sedikit / terendah" SEBELUM kata "laris"
    kata_kurang = [
        "tidak laris", "kurang laris", "kurang laku", "tidak laku", "jarang laku",
        "lambat", "sepi", "terendah", "terkecil", "paling sedikit", "paling dikit", "buncit", "worst",
    ]
    ada_negasi_laris = bool(re.search(r"\b(tidak|kurang|jarang|belum|paling\s+tidak)\b[^\n]{0,20}\b(laris|laku|populer)\b", q))

    if ada(*kata_kurang) or ada_negasi_laris:
        if ada("pendapatan", "omzet", "rupiah", "uang"):
            return "📉 **Produk dengan pendapatan terendah:**\n" + baris(t["Pendapatan"].nsmallest(5), rupiah)
        if ada("unit", "pcs", "barang", "produk", "jumlah", "terjual", "laris", "laku"):
            return ("📉 **Produk kurang/tidak laris (unit terjual paling sedikit):**\n"
                    + baris(t["Unit"].nsmallest(5), fmt_unit))
        return ("📉 **Produk dengan penjualan terendah (berdasarkan unit terjual):**\n"
                + baris(t["Unit"].nsmallest(5), fmt_unit))

    if ada("laris", "terlaris", "populer", "best", "terbanyak", "tertinggi", "teratas"):
        if ada("pendapatan", "omzet", "rupiah", "uang"):
            return "🏆 **Produk dengan pendapatan tertinggi:**\n" + baris(t["Pendapatan"].nlargest(5), rupiah)
        return "🏆 **Produk terlaris (unit terjual terbanyak):**\n" + baris(t["Unit"].nlargest(5), fmt_unit)

    if ada("kategori"):
        return "🧺 **Pendapatan per kategori:**\n" + baris(kat["Pendapatan"], rupiah)
    if ada("kasir"):
        g = df.groupby("Nama Kasir")["Total Pendapatan"].sum().sort_values(ascending=False)
        return "🧑‍💼 **Pendapatan per kasir:**\n" + baris(g, rupiah)
    if ada("bayar", "qris", "tunai", "transfer"):
        g = df.groupby("Metode Pembayaran")["Total Pendapatan"].sum().sort_values(ascending=False)
        return "💳 **Metode pembayaran:**\n" + "\n".join(f"- {n}: {v / g.sum() * 100:.1f}% ({rupiah(v)})" for n, v in g.items())
    if ada("jam", "sibuk", "ramai"):
        ok = df["Waktu Transaksi"].astype(str).str.match(r"^\d{1,2}:\d{2}")
        if not ok.any():
            return "Data Anda tidak memiliki informasi jam transaksi."
        j = df[ok].groupby(df.loc[ok, "Waktu Transaksi"].str.split(":").str[0].astype(int))["Total Pendapatan"].sum()
        top = j.nlargest(3)
        return "⏰ **Jam paling ramai:** " + ", ".join(f"{h:02d}.00 ({rupiah(v)})" for h, v in top.items())
    if ada("hari apa", "per hari", "akhir pekan", "weekend", "senin", "sabtu", "minggu"):
        hr = df.groupby(df["Tanggal Transaksi"].dt.dayofweek)["Total Pendapatan"].sum()
        return "🗓️ **Pendapatan per hari:**\n" + "\n".join(f"- {HARI[i]}: {rupiah(v)}" for i, v in hr.items())
    if ada("turun", "naik", "tumbuh", "tren", "bandingkan", "dibanding"):
        if not lalu:
            return "Data periode pembanding belum tersedia untuk rentang ini."
        g = perubahan(kini["pendapatan"], lalu["pendapatan"])
        return (f"{'📈' if g >= 0 else '📉'} Pendapatan {'naik' if g >= 0 else 'turun'} **{abs(g):.1f}%** "
                f"({rupiah(lalu['pendapatan'])} → {rupiah(kini['pendapatan'])}).")
    # ringkasan umum
    butir = insight_otomatis(df, kini, lalu)
    teks = "\n".join("- " + re.sub(r"</?b>", "**", s) for _, s in butir)
    return (f"📌 **Ringkasan periode ini**\n\nPendapatan {rupiah(kini['pendapatan'])}, keuntungan kotor {rupiah(kini['kotor'])}, "
            f"{kini['transaksi']} transaksi.\n\n{teks}\n\n"
            "_Mode lokal: tanyakan tentang produk terlaris/tidak laris, keuntungan, stok, prediksi, kategori, kasir, jam sibuk, atau metode pembayaran. "
            "Masukkan API key untuk analisis AI yang lebih bebas._")