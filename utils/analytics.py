"""Perhitungan untuk halaman analisis produk, keuntungan, dan stok."""
import numpy as np
import pandas as pd

HARI = ["Senin", "Selasa", "Rabu", "Kamis", "Jumat", "Sabtu", "Minggu"]
HARI_BULAN = 30.44  # rata-rata hari per bulan, sama dengan perhitungan di calculations.ringkasan


# ------------------------------------------------------------------ produk

def tabel_produk(df: pd.DataFrame) -> pd.DataFrame:
    """Satu baris per produk: unit, pendapatan, modal, keuntungan, margin, kontribusi, kelas ABC."""
    g = df.groupby("Nama Produk").agg(
        Kategori=("Kategori Produk", "last"), Unit=("Jumlah Terjual", "sum"),
        Pendapatan=("Total Pendapatan", "sum"), Modal=("Total Modal", "sum"),
        Keuntungan=("Total Keuntungan", "sum"), Transaksi=("ID Transaksi", "nunique"),
    )
    g["Margin (%)"] = np.where(g["Pendapatan"] > 0, g["Keuntungan"] / g["Pendapatan"] * 100, 0.0)
    total = g["Pendapatan"].sum()
    g["Kontribusi (%)"] = g["Pendapatan"] / total * 100 if total > 0 else 0.0
    g = g.sort_values("Pendapatan", ascending=False)
    sebelum = g["Kontribusi (%)"].cumsum() - g["Kontribusi (%)"]
    g["Kelas ABC"] = np.where(sebelum < 80, "A", np.where(sebelum < 95, "B", "C"))
    return g


def produk_tanpa_penjualan(semua_tersaring: pd.DataFrame, df: pd.DataFrame) -> pd.DataFrame:
    """Produk yang pernah terjual tetapi tidak terjual pada periode terpilih."""
    ada = set(df["Nama Produk"])
    sisa = semua_tersaring[~semua_tersaring["Nama Produk"].isin(ada)]
    if sisa.empty:
        return pd.DataFrame(columns=["Kategori", "Terakhir Terjual", "Total Unit Pernah Terjual"])
    return sisa.groupby("Nama Produk").agg(
        Kategori=("Kategori Produk", "last"), **{"Terakhir Terjual": ("Tanggal Transaksi", "max"),
                                                 "Total Unit Pernah Terjual": ("Jumlah Terjual", "sum")}
    ).sort_values("Terakhir Terjual")


def tabel_kategori(df: pd.DataFrame) -> pd.DataFrame:
    g = df.groupby("Kategori Produk").agg(
        Unit=("Jumlah Terjual", "sum"), Pendapatan=("Total Pendapatan", "sum"),
        Modal=("Total Modal", "sum"), Keuntungan=("Total Keuntungan", "sum"))
    g["Margin (%)"] = np.where(g["Pendapatan"] > 0, g["Keuntungan"] / g["Pendapatan"] * 100, 0.0)
    return g.sort_values("Pendapatan", ascending=False)


# ------------------------------------------------------------------ keuntungan

def profit_bulanan(df: pd.DataFrame, biaya_bulanan: float, filter_: dict, mulai, selesai) -> pd.DataFrame:
    """Pendapatan, modal, keuntungan kotor dan bersih (bila biaya diisi) per bulan."""
    m = df.groupby(df["Tanggal Transaksi"].dt.to_period("M"))[["Total Pendapatan", "Total Modal", "Total Keuntungan"]].sum()
    m.columns = ["Pendapatan", "Modal", "Kotor"]
    hari = pd.Series(1, index=pd.date_range(mulai, selesai))
    if filter_.get("tahun"):
        hari = hari[hari.index.year.isin(filter_["tahun"])]
    if filter_.get("bulan"):
        hari = hari[hari.index.month.isin(filter_["bulan"])]
    per_bulan = hari.groupby(hari.index.to_period("M")).sum()
    m["Hari"] = per_bulan.reindex(m.index).fillna(0)
    m["Biaya Operasional"] = biaya_bulanan * m["Hari"] / HARI_BULAN if biaya_bulanan > 0 else np.nan
    m["Bersih"] = m["Kotor"] - m["Biaya Operasional"] if biaya_bulanan > 0 else np.nan
    m["Margin Kotor (%)"] = np.where(m["Pendapatan"] > 0, m["Kotor"] / m["Pendapatan"] * 100, 0.0)
    return m


def titik_impas(pendapatan: float, kotor: float, biaya_periode: float):
    """Pendapatan minimum agar biaya operasional tertutup, pada margin kotor saat ini. None bila margin <= 0."""
    if pendapatan <= 0 or kotor <= 0:
        return None
    return biaya_periode / (kotor / pendapatan)


# ------------------------------------------------------------------ stok

STATUS_URUT = ["Habis", "Kritis", "Menipis", "Aman", "Berlebih", "Tidak Bergerak"]


def analisis_stok(data: pd.DataFrame, sampai: pd.Timestamp, target_hari: int = 14) -> pd.DataFrame:
    """Status stok per produk per tanggal `sampai`, memakai laju jual 30 hari terakhir."""
    d = data[(data["Tanggal Transaksi"] <= sampai)]
    if d.empty:
        return pd.DataFrame()
    d = d.sort_values(["Tanggal Transaksi", "Waktu Transaksi"], kind="stable")
    akhir = d.groupby("Nama Produk").agg(
        Kategori=("Kategori Produk", "last"), Stok=("Stok Akhir", "last"),
        **{"Harga Beli": ("Harga Beli", "last"), "Harga Jual": ("Harga Jual", "last"),
           "Terakhir Terjual": ("Tanggal Transaksi", "max")})
    akhir = akhir[akhir["Stok"].notna()]
    if akhir.empty:
        return pd.DataFrame()
    mulai = max(sampai - pd.Timedelta(days=29), d["Tanggal Transaksi"].min())
    hari = (sampai - mulai).days + 1
    laju = d[d["Tanggal Transaksi"] >= mulai].groupby("Nama Produk")["Jumlah Terjual"].sum() / hari
    akhir["Laju Jual/Hari"] = laju.reindex(akhir.index).fillna(0.0)
    with np.errstate(divide="ignore", invalid="ignore"):
        akhir["Sisa Hari"] = np.where(akhir["Laju Jual/Hari"] > 0, akhir["Stok"] / akhir["Laju Jual/Hari"], np.inf)
    s = akhir["Sisa Hari"]
    akhir["Status"] = np.select(
        [akhir["Stok"] <= 0, s <= 3, s <= 7, s <= 30, np.isfinite(s)],
        ["Habis", "Kritis", "Menipis", "Aman", "Berlebih"], default="Tidak Bergerak")
    akhir["Saran Restock (unit)"] = np.ceil(np.maximum(0, akhir["Laju Jual/Hari"] * target_hari - akhir["Stok"])).astype(int)
    akhir["Nilai Persediaan"] = akhir["Stok"].clip(lower=0) * akhir["Harga Beli"]
    return akhir.sort_values("Sisa Hari")


def stok_harian(data: pd.DataFrame, produk: str) -> pd.Series:
    """Stok akhir hari untuk satu produk."""
    d = data[data["Nama Produk"] == produk].sort_values(["Tanggal Transaksi", "Waktu Transaksi"], kind="stable")
    return d.groupby("Tanggal Transaksi")["Stok Akhir"].last().dropna()
