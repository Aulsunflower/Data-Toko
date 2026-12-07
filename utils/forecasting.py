"""Prakiraan pendapatan harian: tren teredam + pola musiman hari dalam seminggu (NumPy murni)."""
import numpy as np
import pandas as pd

PHI = 0.98  # peredam tren: kenaikan/penurunan tidak diekstrapolasi tanpa batas


def seri_harian(df: pd.DataFrame, sampai: pd.Timestamp, kolom: str = "Total Pendapatan") -> pd.Series:
    """Total per hari sampai tanggal `sampai`; hari tanpa transaksi bernilai 0."""
    d = df[df["Tanggal Transaksi"] <= sampai]
    if d.empty:
        return pd.Series(dtype=float)
    s = d.groupby("Tanggal Transaksi")[kolom].sum()
    return s.reindex(pd.date_range(s.index.min(), sampai), fill_value=0.0)


def _indeks_musim(y: pd.Series) -> np.ndarray:
    ma = y.rolling(7, center=True).mean()
    rasio = (y / ma.replace(0, np.nan)).replace([np.inf, -np.inf], np.nan)
    s = rasio.groupby(y.index.dayofweek).mean().reindex(range(7))
    s = s.fillna(1.0)
    return (s / s.mean()).to_numpy()


def _model(y: pd.Series):
    n = len(y)
    musim = _indeks_musim(y) if n >= 21 else np.ones(7)
    dow = y.index.dayofweek.to_numpy()
    des = y.to_numpy() / musim[dow]
    t = np.arange(n)
    b, a = np.polyfit(t, des, 1)
    cocok = (a + b * t) * musim[dow]
    sigma = float(np.std(y.to_numpy() - cocok, ddof=2)) if n > 3 else 0.0
    return a, b, musim, sigma


def prakiraan(y: pd.Series, horizon: int, jendela: int = 90, tambahan_persen: float = 0.0) -> pd.DataFrame:
    """DataFrame prakiraan dengan kolom Perkiraan, Bawah, Atas (rentang sekitar 80%)."""
    y = y.iloc[-jendela:]
    n = len(y)
    if n < 14:
        raise ValueError("Data kurang dari 14 hari — prakiraan belum dapat dihitung.")
    a, b, musim, sigma = _model(y)
    h = np.arange(1, horizon + 1)
    level = a + b * (n - 1)
    dasar = level + b * np.cumsum(PHI ** h)
    tgl = pd.date_range(y.index[-1] + pd.Timedelta(days=1), periods=horizon)
    f = np.maximum(dasar * musim[tgl.dayofweek], 0) * (1 + tambahan_persen / 100)
    lebar = 1.28 * sigma * (1 + 0.01 * h)
    return pd.DataFrame({"Perkiraan": f, "Bawah": np.maximum(f - lebar, 0), "Atas": f + lebar}, index=tgl)


def uji_mundur(y: pd.Series, jendela: int = 90, uji: int = 14) -> dict | None:
    """Latih tanpa `uji` hari terakhir, lalu bandingkan dengan kenyataan dan dengan metode naif
    (rata-rata 7 hari terakhir)."""
    if len(y) < 14 + uji:
        return None
    latih, nyata = y.iloc[:-uji], y.iloc[-uji:]
    ramal = prakiraan(latih, uji, jendela)["Perkiraan"]
    naif = np.full(uji, latih.iloc[-7:].mean())
    sebenarnya = nyata.to_numpy()

    def mape(p):
        m = sebenarnya > 0
        return float(np.mean(np.abs(p[m] - sebenarnya[m]) / sebenarnya[m]) * 100) if m.any() else np.nan

    total = sebenarnya.sum()
    return dict(
        mape=mape(ramal.to_numpy()), mape_naif=mape(naif),
        galat_total=float((ramal.sum() - total) / total * 100) if total > 0 else np.nan,
        hari=uji,
    )


def prakiraan_produk(df: pd.DataFrame, sampai: pd.Timestamp, horizon: int) -> pd.DataFrame:
    """Perkiraan kebutuhan unit per produk: laju 28 hari terakhir x penyesuaian tren (dibatasi 0,7–1,3)."""
    d = df[df["Tanggal Transaksi"] <= sampai]
    if d.empty:
        return pd.DataFrame()
    mulai = max(sampai - pd.Timedelta(days=27), d["Tanggal Transaksi"].min())
    hari = (sampai - mulai).days + 1
    w = d[d["Tanggal Transaksi"] >= mulai]
    laju = w.groupby("Nama Produk")["Jumlah Terjual"].sum() / hari
    if hari >= 14:
        sep = mulai + pd.Timedelta(days=hari // 2)
        baru = w[w["Tanggal Transaksi"] >= sep].groupby("Nama Produk")["Jumlah Terjual"].sum() / ((sampai - sep).days + 1)
        lama = w[w["Tanggal Transaksi"] < sep].groupby("Nama Produk")["Jumlah Terjual"].sum() / max((sep - mulai).days, 1)
        faktor = (baru / lama.replace(0, np.nan)).reindex(laju.index).fillna(1.0).clip(0.7, 1.3)
    else:
        faktor = pd.Series(1.0, index=laju.index)
    hasil = pd.DataFrame({"Laju Kini/Hari": laju, "Faktor Tren": faktor})
    hasil["Perkiraan Unit"] = np.ceil(laju * faktor * horizon)
    ada_stok = d.sort_values(["Tanggal Transaksi", "Waktu Transaksi"], kind="stable").groupby("Nama Produk")["Stok Akhir"].last()
    hasil["Stok Saat Ini"] = ada_stok.reindex(hasil.index)
    hasil["Kekurangan"] = np.where(hasil["Stok Saat Ini"].notna(),
                                   np.maximum(hasil["Perkiraan Unit"] - hasil["Stok Saat Ini"], 0), np.nan)
    return hasil.sort_values("Perkiraan Unit", ascending=False)
