"""Membaca, memetakan kolom, memvalidasi, dan membersihkan data unggahan (CSV/Excel)."""
import re
from io import BytesIO

import numpy as np
import pandas as pd

KOLOM_STANDAR = [
    "ID Transaksi", "Tanggal Transaksi", "Waktu Transaksi", "Nama Produk", "Kategori Produk",
    "Jumlah Terjual", "Harga Beli", "Harga Jual", "Total Modal", "Total Pendapatan",
    "Total Keuntungan", "Stok Awal", "Stok Masuk", "Stok Keluar", "Stok Akhir",
    "Metode Pembayaran", "Nama Kasir",
]
WAJIB = {
    "Tanggal Transaksi": "tanggal transaksi",
    "Nama Produk": "nama produk",
    "Jumlah Terjual": "jumlah terjual",
}
KOLOM_ANGKA = ["Jumlah Terjual", "Harga Beli", "Harga Jual", "Total Modal", "Total Pendapatan",
               "Total Keuntungan", "Stok Awal", "Stok Masuk", "Stok Keluar", "Stok Akhir"]

# Nama alternatif yang sering dipakai (sudah dalam huruf kecil, tanpa _ dan -).
ALIAS = {
    "ID Transaksi": ["id transaksi", "no transaksi", "nomor transaksi", "invoice", "no invoice", "no faktur",
                     "no nota", "nota", "order id", "transaction id", "id"],
    "Tanggal Transaksi": ["tanggal transaksi", "tanggal", "tgl transaksi", "tgl", "date", "order date",
                          "tanggal penjualan", "transaction date"],
    "Waktu Transaksi": ["waktu transaksi", "waktu", "jam", "jam transaksi", "time"],
    "Nama Produk": ["nama produk", "produk", "nama barang", "barang", "item", "nama item", "product",
                    "product name"],
    "Kategori Produk": ["kategori produk", "kategori", "category", "jenis", "jenis barang", "jenis produk"],
    "Jumlah Terjual": ["jumlah terjual", "jumlah", "qty", "quantity", "kuantitas", "banyak", "unit terjual",
                       "terjual", "jml"],
    "Harga Beli": ["harga beli", "harga modal", "modal satuan", "hpp", "harga pokok", "cost", "cost price"],
    "Harga Jual": ["harga jual", "harga satuan", "harga", "price", "unit price", "selling price"],
    "Total Modal": ["total modal", "total hpp", "total cost", "jumlah modal", "modal"],
    "Total Pendapatan": ["total pendapatan", "pendapatan", "omzet", "total penjualan", "penjualan", "revenue",
                         "sales", "subtotal", "total harga", "total"],
    "Total Keuntungan": ["total keuntungan", "keuntungan", "laba", "profit", "untung"],
    "Stok Awal": ["stok awal", "stock awal", "opening stock"],
    "Stok Masuk": ["stok masuk", "stock masuk", "barang masuk", "restock"],
    "Stok Keluar": ["stok keluar", "stock keluar", "barang keluar"],
    "Stok Akhir": ["stok akhir", "sisa stok", "stok tersisa", "stok", "stock", "stock akhir"],
    "Metode Pembayaran": ["metode pembayaran", "metode bayar", "pembayaran", "payment", "payment method"],
    "Nama Kasir": ["nama kasir", "kasir", "cashier", "petugas", "pegawai"],
}


def _norm(teks) -> str:
    return re.sub(r"\s+", " ", re.sub(r"[_\-.]+", " ", str(teks))).strip().lower()


def _txt(s: pd.Series) -> pd.Series:
    """Teks bersih: sel kosong menjadi string kosong."""
    t = s.astype("object").where(s.notna(), "").astype(str).str.strip()
    return t.replace({"nan": "", "None": "", "NaN": ""})


def baca_berkas(nama: str, isi: bytes) -> pd.DataFrame:
    """Baca CSV (pemisah koma/titik koma/tab terdeteksi otomatis) atau Excel menjadi DataFrame."""
    if nama.lower().endswith((".xlsx", ".xlsm", ".xls")):
        return pd.read_excel(BytesIO(isi))
    galat = None
    for enc in ("utf-8-sig", "utf-8", "cp1252", "latin-1"):
        try:
            teks = isi.decode(enc)
        except UnicodeDecodeError as e:
            galat = e
            continue
        for sep in (None, ","):
            try:
                df = pd.read_csv(BytesIO(teks.encode("utf-8")), sep=sep, engine="python", dtype=str)
                if df.shape[1] >= 2 or sep == ",":
                    return df
            except Exception as e:  # noqa: BLE001 - coba pengaturan berikutnya
                galat = e
    raise ValueError(f"Berkas tidak dapat dibaca sebagai CSV: {galat}")


def tebak_pemetaan(kolom_csv: list) -> dict:
    """Cocokkan kolom berkas dengan kolom standar berdasarkan nama. Nilai None = tidak ditemukan."""
    peta_norm = {}
    for k in kolom_csv:
        peta_norm.setdefault(_norm(k), k)
    dipakai, hasil = set(), {}
    for std in KOLOM_STANDAR:
        hasil[std] = None
        for a in [_norm(std)] + ALIAS[std]:
            if a in peta_norm and peta_norm[a] not in dipakai:
                hasil[std] = peta_norm[a]
                dipakai.add(peta_norm[a])
                break
    return hasil


# ---------------------------------------------------------------- penguraian nilai

_ID = re.compile(r"^-?\d{1,3}(\.\d{3})+(,\d+)?$")        # 1.234.567,89
_EN = re.compile(r"^-?\d{1,3}(,\d{3})+(\.\d+)?$")        # 1,234,567.89
_KOMA = re.compile(r"^-?\d+,\d+$")                        # 12,5


def _angka_satu(v):
    if isinstance(v, (int, float, np.integer, np.floating)):
        return float(v)
    if v is None:
        return np.nan
    t = re.sub(r"(?i)rp\.?|idr|\s", "", str(v))
    if t in ("", "-", "nan", "None"):
        return np.nan
    if _ID.match(t):
        t = t.replace(".", "").replace(",", ".")
    elif _EN.match(t):
        t = t.replace(",", "")
    elif _KOMA.match(t):
        t = t.replace(",", ".")
    try:
        return float(t)
    except ValueError:
        return np.nan


def ke_angka(s: pd.Series) -> pd.Series:
    if pd.api.types.is_numeric_dtype(s):
        return pd.to_numeric(s, errors="coerce").astype(float)
    return s.map(_angka_satu).astype(float)


FORMAT_TANGGAL = [
    "%Y-%m-%d", "%d/%m/%Y", "%d-%m-%Y", "%Y/%m/%d", "%m/%d/%Y", "%d/%m/%y", "%d-%m-%y", "%d.%m.%Y",
    "%Y-%m-%d %H:%M:%S", "%Y-%m-%d %H:%M", "%d/%m/%Y %H:%M:%S", "%d/%m/%Y %H:%M",
    "%d-%m-%Y %H:%M:%S", "%d-%m-%Y %H:%M", "%m/%d/%Y %H:%M:%S", "%m/%d/%Y %H:%M",
    "%Y-%m-%dT%H:%M:%S", "%d %B %Y", "%d %b %Y",
]


def ke_tanggal(s: pd.Series) -> pd.Series:
    """Deteksi format tanggal terbaik (harian-bulan-tahun didahulukan dibanding bulan-hari-tahun)."""
    if pd.api.types.is_datetime64_any_dtype(s):
        return pd.to_datetime(s, errors="coerce")
    t = s.astype(str).str.strip()
    t = t.where(~s.isna(), None)
    terbaik, skor = None, -1
    for fmt in FORMAT_TANGGAL:
        h = pd.to_datetime(t, format=fmt, errors="coerce")
        n = int(h.notna().sum())
        if n > skor:
            terbaik, skor = h, n
        if n == int(t.notna().sum()):
            break
    if skor < int(t.notna().sum()) * 0.5:  # cadangan: biarkan pandas menebak
        try:
            h = pd.to_datetime(t, errors="coerce", dayfirst=True, format="mixed")
        except (TypeError, ValueError):
            h = pd.to_datetime(t, errors="coerce", dayfirst=True)
        if int(h.notna().sum()) > skor:
            terbaik = h
    return terbaik


def _jam(s: pd.Series) -> pd.Series:
    t = s.astype(str).str.strip()
    hasil = pd.Series(pd.NaT, index=s.index, dtype="datetime64[ns]")
    for fmt in ("%H:%M:%S", "%H:%M", "%H.%M", "%I:%M %p"):
        h = pd.to_datetime(t, format=fmt, errors="coerce")
        hasil = hasil.fillna(h)
    return hasil.dt.strftime("%H:%M").fillna("")


# ---------------------------------------------------------------- proses utama

def proses(raw: pd.DataFrame, peta: dict):
    """Ubah data mentah + pemetaan menjadi tabel standar DataKita.

    Mengembalikan (df atau None, laporan). laporan: kesalahan, peringatan, dibuang (alasan -> jumlah),
    baris_awal, baris_akhir.
    """
    lap = dict(kesalahan=[], peringatan=[], dibuang={}, baris_awal=len(raw), baris_akhir=0)
    peta = {k: v for k, v in peta.items() if v and v in raw.columns}

    for k, nama in WAJIB.items():
        if k not in peta:
            lap["kesalahan"].append(f"Kolom **{k}** wajib dipetakan.")
    if "Harga Jual" not in peta and "Total Pendapatan" not in peta:
        lap["kesalahan"].append("Petakan **Harga Jual** atau **Total Pendapatan** (salah satunya wajib).")
    if lap["kesalahan"]:
        return None, lap

    d = pd.DataFrame({k: raw[v] for k, v in peta.items()}).copy()
    d.index = range(len(d))

    # tanggal (dan jam bila tertanam di kolom tanggal)
    tgl = ke_tanggal(d["Tanggal Transaksi"])
    jam_tanam = tgl.dt.strftime("%H:%M")
    ada_jam_tanam = bool(tgl.notna().any() and (tgl.dropna().dt.normalize() != tgl.dropna()).any())
    d["Tanggal Transaksi"] = tgl.dt.normalize()

    for k in KOLOM_ANGKA:
        if k in d:
            d[k] = ke_angka(d[k])

    d["Nama Produk"] = _txt(d["Nama Produk"])

    if "Waktu Transaksi" in d:
        d["Waktu Transaksi"] = _jam(d["Waktu Transaksi"])
    elif ada_jam_tanam:
        d["Waktu Transaksi"] = jam_tanam.fillna("")
    else:
        d["Waktu Transaksi"] = ""
        lap["peringatan"].append("Tidak ada kolom waktu transaksi: analisis jam sibuk tidak tersedia.")

    # harga dan total
    q = d["Jumlah Terjual"]
    if "Harga Jual" not in d:
        d["Harga Jual"] = d["Total Pendapatan"] / q.replace(0, np.nan)
    if "Total Pendapatan" not in d:
        d["Total Pendapatan"] = q * d["Harga Jual"]
    if "Harga Beli" not in d and "Total Modal" in d:
        d["Harga Beli"] = d["Total Modal"] / q.replace(0, np.nan)
    if "Total Modal" not in d and "Harga Beli" in d:
        d["Total Modal"] = q * d["Harga Beli"]
    if "Total Modal" not in d:
        d["Harga Beli"] = 0.0
        d["Total Modal"] = 0.0
        lap["peringatan"].append("Tidak ada data modal (Harga Beli / Total Modal): modal dianggap Rp 0, sehingga "
                                 "keuntungan sama dengan pendapatan. Lengkapi kolom modal agar analisis keuntungan akurat.")
    if "Total Keuntungan" not in d:
        d["Total Keuntungan"] = d["Total Pendapatan"] - d["Total Modal"]

    # buang baris tidak valid
    def buang(mask, alasan):
        n = int(mask.sum())
        if n:
            lap["dibuang"][alasan] = lap["dibuang"].get(alasan, 0) + n
        return ~mask

    ok = buang(d["Tanggal Transaksi"].isna(), "Tanggal kosong atau tidak terbaca")
    ok &= buang((d["Nama Produk"] == "") & ok, "Nama produk kosong")
    ok &= buang((d["Jumlah Terjual"].isna() | (d["Jumlah Terjual"] <= 0)) & ok, "Jumlah terjual kosong, nol, atau negatif")
    ok &= buang((d["Total Pendapatan"].isna() | (d["Total Pendapatan"] < 0)) & ok, "Pendapatan kosong atau negatif")
    d = d[ok].copy()

    d["Total Modal"] = d["Total Modal"].fillna(0)
    d["Harga Beli"] = d["Harga Beli"].fillna(0)
    d["Total Keuntungan"] = d["Total Keuntungan"].fillna(d["Total Pendapatan"] - d["Total Modal"])

    # kolom teks / opsional
    if "ID Transaksi" in d:
        d["ID Transaksi"] = _txt(d["ID Transaksi"])
        kosong = d["ID Transaksi"] == ""
        d.loc[kosong, "ID Transaksi"] = [f"TRX-{i:06d}" for i in range(1, int(kosong.sum()) + 1)]
        dup = d.duplicated(keep="first")
        if dup.any():
            lap["dibuang"]["Baris identik ganda"] = int(dup.sum())
            d = d[~dup]
    else:
        d["ID Transaksi"] = [f"TRX-{i:06d}" for i in range(1, len(d) + 1)]
        lap["peringatan"].append("Tidak ada kolom ID Transaksi: setiap baris dihitung sebagai satu transaksi.")
    for k, isi in [("Kategori Produk", "Tanpa Kategori"), ("Metode Pembayaran", "Tidak Diketahui"),
                   ("Nama Kasir", "Tidak Diketahui")]:
        if k not in d:
            d[k] = isi
        else:
            d[k] = _txt(d[k]).replace({"": isi})
    for k in ["Stok Awal", "Stok Masuk", "Stok Keluar", "Stok Akhir"]:
        if k not in d:
            d[k] = np.nan
    if d["Stok Akhir"].isna().all():
        lap["peringatan"].append("Tidak ada kolom stok akhir: halaman Analisis Stok dan peringatan stok menipis tidak tersedia.")
    if "Kategori Produk" not in peta:
        lap["peringatan"].append("Tidak ada kolom kategori: semua produk dimasukkan ke 'Tanpa Kategori'.")
    if "Metode Pembayaran" not in peta:
        lap["peringatan"].append("Tidak ada kolom metode pembayaran.")

    if d.empty:
        lap["kesalahan"].append("Tidak ada baris valid setelah pembersihan. Periksa pemetaan kolom dan format tanggal/angka.")
        return None, lap

    d = d.sort_values(["Tanggal Transaksi", "Waktu Transaksi"], kind="stable").reset_index(drop=True)
    d = d[KOLOM_STANDAR]
    lap["baris_akhir"] = len(d)
    if (d["Tanggal Transaksi"].max() - d["Tanggal Transaksi"].min()).days < 6:
        lap["peringatan"].append("Rentang data kurang dari 7 hari: grafik tren dan prediksi akan sangat terbatas.")
    return d, lap


def template_csv() -> bytes:
    contoh = pd.DataFrame([
        ["TRX-000001", "2026-12-01", "08:15", "Beras Premium 5 kg", "Beras", 2, 68000, 76000, 120, 0, 2, 118],
        ["TRX-000002", "2026-12-01", "09:02", "Minyak Goreng 1 Liter", "Minyak Goreng", 3, 16500, 19000, 80, 0, 3, 77],
        ["TRX-000003", "2026-12-02", "10:40", "Mi Instan", "Mi Instan", 10, 2800, 3500, 400, 100, 10, 490],
    ], columns=["ID Transaksi", "Tanggal Transaksi", "Waktu Transaksi", "Nama Produk", "Kategori Produk",
                "Jumlah Terjual", "Harga Beli", "Harga Jual", "Stok Awal", "Stok Masuk", "Stok Keluar", "Stok Akhir"])
    contoh["Metode Pembayaran"] = ["Tunai", "QRIS", "Tunai"]
    contoh["Nama Kasir"] = ["Sari", "Budi", "Sari"]
    return contoh.to_csv(index=False).encode("utf-8-sig")


def info_data(df: pd.DataFrame) -> dict:
    """Kemampuan data: dipakai halaman untuk menampilkan atau menyembunyikan analisis tertentu."""
    return dict(
        ada_modal=bool((df["Total Modal"] > 0).any()),
        ada_stok=bool(df["Stok Akhir"].notna().any()),
        ada_masuk=bool(df["Stok Masuk"].notna().any()),
        ada_waktu=bool(df["Waktu Transaksi"].astype(str).str.match(r"^\d{1,2}:\d{2}").any()),
    )
