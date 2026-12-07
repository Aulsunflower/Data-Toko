"""Penerapan filter global."""
import pandas as pd


def saring(df: pd.DataFrame, filter_: dict, mulai=None, selesai=None) -> pd.DataFrame:
    """Terapkan filter pilihan, ditambah rentang tanggal bila diberikan."""
    m = pd.Series(True, index=df.index)
    tgl = df["Tanggal Transaksi"]
    if mulai is not None:
        m &= tgl.between(mulai, selesai)
    for kunci, nilai in filter_.items():
        if not nilai:
            continue
        kolom = tgl.dt.year if kunci == "tahun" else tgl.dt.month if kunci == "bulan" else df[kunci]
        m &= kolom.isin(nilai)
    return df[m]


def periode_sebelumnya(df: pd.DataFrame, filter_: dict, mulai, selesai):
    """Periode sepanjang sama tepat sebelum rentang terpilih.

    Mengembalikan (None, mulai, selesai) bila data tidak mencakup periode itu secara penuh.
    Filter tahun dan bulan tidak dipakai untuk pembanding.
    """
    panjang = (selesai - mulai).days + 1
    s2 = mulai - pd.Timedelta(days=1)
    m2 = mulai - pd.Timedelta(days=panjang)
    if filter_.get("tahun") or filter_.get("bulan") or m2 < df["Tanggal Transaksi"].min():
        return None, m2, s2
    lain = {k: v for k, v in filter_.items() if k not in ("tahun", "bulan")}
    return saring(df, lain, m2, s2), m2, s2


def jumlah_hari(filter_: dict, mulai, selesai) -> int:
    """Banyaknya hari kalender dalam rentang yang lolos filter tahun/bulan."""
    h = pd.date_range(mulai, selesai)
    if filter_.get("tahun"):
        h = h[h.year.isin(filter_["tahun"])]
    if filter_.get("bulan"):
        h = h[h.month.isin(filter_["bulan"])]
    return len(h)
