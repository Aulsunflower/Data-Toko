"""Pembuatan dan pemuatan data demo toko sembako."""
from pathlib import Path

import numpy as np
import pandas as pd
import streamlit as st

FILE_DEMO = Path(__file__).resolve().parent.parent / "data" / "demo_penjualan.csv"

# nama, kategori, harga beli, harga jual, bobot popularitas, jumlah maksimum per transaksi
PRODUK = [
    ("Beras Premium 5 kg", "Beras", 68000, 76000, 7, 3),
    ("Beras Medium 5 kg", "Beras", 60000, 66500, 9, 3),
    ("Minyak Goreng 1 Liter", "Minyak Goreng", 16500, 19000, 12, 4),
    ("Gula Pasir 1 kg", "Gula", 15500, 18000, 10, 4),
    ("Telur Ayam 1 Rak", "Telur", 50000, 57000, 7, 2),
    ("Tepung Terigu 1 kg", "Tepung", 10500, 13000, 6, 4),
    ("Mi Instan", "Mi Instan", 2800, 3500, 16, 20),
    ("Kopi Sachet", "Kopi dan Teh", 1200, 1700, 11, 20),
    ("Teh Celup 25 pcs", "Kopi dan Teh", 5500, 7500, 5, 4),
    ("Susu Kental Manis", "Susu", 11000, 13500, 7, 5),
    ("Garam 500 gram", "Garam", 4000, 5500, 4, 4),
    ("Kecap Manis 520 ml", "Bumbu Dapur", 19000, 23500, 4, 3),
    ("Bawang Putih 500 gram", "Bumbu Dapur", 17000, 21500, 5, 3),
    ("Sabun Cuci Piring 750 ml", "Kebutuhan Rumah Tangga", 12500, 16000, 5, 3),
    ("Deterjen 800 gram", "Kebutuhan Rumah Tangga", 18000, 22500, 4, 3),
]


def buat_data_demo(akhir: pd.Timestamp, hari: int = 430, seed: int = 42) -> pd.DataFrame:
    """Simulasi transaksi kronologis dengan stok yang selalu konsisten."""
    rng = np.random.default_rng(seed)
    tanggal = pd.date_range(end=akhir.normalize(), periods=hari)
    bobot = np.array([p[4] for p in PRODUK], dtype=float)
    bobot /= bobot.sum()
    stok = [p[5] * 25 for p in PRODUK]
    jam = np.arange(7, 21)
    bobot_jam = np.array([6, 9, 9, 7, 6, 6, 5, 5, 6, 9, 11, 9, 7, 5], dtype=float)
    bobot_jam /= bobot_jam.sum()
    baris, nomor = [], 0

    for i, t in enumerate(tanggal):
        faktor = 1 + 0.25 * i / hari            # pertumbuhan usaha
        if t.dayofweek >= 5:
            faktor *= 1.25                      # akhir pekan lebih ramai
        if t.day <= 5 or t.day >= 26:
            faktor *= 1.18                      # periode gajian
        if t.month in (2, 3):
            faktor *= 1.2                       # Ramadan dan Lebaran 2026
        if t.month == 12:
            faktor *= 1.1
        n = max(4, rng.poisson(11 * faktor))
        waktu = sorted(int(h) * 60 + int(rng.integers(0, 60)) for h in rng.choice(jam, n, p=bobot_jam))
        for menit in waktu:
            k = int(rng.choice(len(PRODUK), p=bobot))
            nama, kategori, beli, jual, _, maks = PRODUK[k]
            # kenaikan harga bertahap setiap sekitar empat bulan
            naik = 1 + 0.015 * (i // 120)
            beli = int(round(beli * naik / 100) * 100)
            jual = int(round(jual * naik / 100) * 100)
            qty = int(min(maks, 1 + rng.geometric(min(0.8, 2.2 / maks)) - 1))
            awal = stok[k]
            masuk = maks * int(rng.integers(18, 30)) if awal < maks * 6 else 0
            keluar = min(qty, awal + masuk)
            akhir_stok = awal + masuk - keluar
            stok[k] = akhir_stok
            nomor += 1
            baris.append((
                f"TRX-{nomor:06d}", t.date().isoformat(), f"{menit // 60:02d}:{menit % 60:02d}",
                nama, kategori, keluar, beli, jual, keluar * beli, keluar * jual,
                keluar * (jual - beli), awal, masuk, keluar, akhir_stok,
                str(rng.choice(["Tunai", "QRIS", "Transfer Bank", "Kartu Debit"], p=[0.52, 0.28, 0.12, 0.08])),
                str(rng.choice(["Sari", "Budi", "Andi", "Dewi"])),
            ))

    kolom = ["ID Transaksi", "Tanggal Transaksi", "Waktu Transaksi", "Nama Produk", "Kategori Produk",
             "Jumlah Terjual", "Harga Beli", "Harga Jual", "Total Modal", "Total Pendapatan",
             "Total Keuntungan", "Stok Awal", "Stok Masuk", "Stok Keluar", "Stok Akhir",
             "Metode Pembayaran", "Nama Kasir"]
    return pd.DataFrame(baris, columns=kolom)


@st.cache_data(show_spinner="Menyiapkan data demo...")
def muat_data_demo(hari_ini: str) -> pd.DataFrame:
    """Data demo selalu berakhir pada tanggal hari ini agar filter cepat relevan."""
    df = None
    if FILE_DEMO.exists():
        df = pd.read_csv(FILE_DEMO)
        if df["Tanggal Transaksi"].max() != hari_ini:
            df = None
    if df is None:
        df = buat_data_demo(pd.Timestamp(hari_ini))
        try:
            FILE_DEMO.parent.mkdir(exist_ok=True)
            df.to_csv(FILE_DEMO, index=False)
        except OSError:
            pass  # folder hanya-baca: tetap pakai data di memori
    df["Tanggal Transaksi"] = pd.to_datetime(df["Tanggal Transaksi"])
    return df


def _normalisasi_df(df: pd.DataFrame) -> pd.DataFrame:
    """Pastikan tipe data kolom utama konsisten untuk data unggahan maupun demo."""
    out = df.copy()
    if "Tanggal Transaksi" in out.columns:
        out["Tanggal Transaksi"] = pd.to_datetime(out["Tanggal Transaksi"], errors="coerce")
        out = out.dropna(subset=["Tanggal Transaksi"])
    for kol in [
        "Jumlah Terjual", "Harga Beli", "Harga Jual",
        "Total Modal", "Total Pendapatan", "Total Keuntungan",
        "Stok Awal", "Stok Masuk", "Stok Keluar", "Stok Akhir",
    ]:
        if kol in out.columns:
            out[kol] = pd.to_numeric(out[kol], errors="coerce").fillna(0)
    return out


def muat_data_aktif(hari_ini: str | None = None) -> pd.DataFrame:
    """Kembalikan data unggahan jika tersedia, jika tidak pakai data demo."""
    if hari_ini is None:
        hari_ini = pd.Timestamp.today().strftime("%Y-%m-%d")

    unggahan = st.session_state.get("data_unggahan")
    if isinstance(unggahan, pd.DataFrame) and not unggahan.empty:
        df_aktif = _normalisasi_df(unggahan)
        st.session_state.data = df_aktif
        return df_aktif

    df_demo = muat_data_demo(hari_ini)
    st.session_state.data = df_demo.copy()
    return df_demo.copy()


def set_data_unggahan(df: pd.DataFrame, nama_berkas: str = "data_unggahan.csv") -> None:
    """Simpan data hasil unggahan sebagai sumber data aktif di seluruh halaman."""
    df_bersih = _normalisasi_df(df)
    st.session_state.data_unggahan = df_bersih
    st.session_state.data = df_bersih.copy()
    st.session_state.nama_unggahan = nama_berkas
    for k in ("laporan_siap", "riwayat_ai"):
        st.session_state.pop(k, None)
    st.cache_data.clear()


def reset_ke_data_demo(hari_ini: str | None = None) -> pd.DataFrame:
    """Hapus data unggahan dan kembalikan aplikasi ke data demo."""
    for k in ("data_unggahan", "nama_unggahan", "laporan_siap", "riwayat_ai"):
        st.session_state.pop(k, None)
    st.cache_data.clear()
    return muat_data_aktif(hari_ini)