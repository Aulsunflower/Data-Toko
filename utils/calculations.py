"""Perhitungan KPI, perbandingan periode, dan insight otomatis."""
import pandas as pd


def rupiah(x: float) -> str:
    tanda = "-" if x < 0 else ""
    return f"{tanda}Rp {abs(x):,.0f}".replace(",", ".")


def persen(x: float) -> str:
    return f"{x:+.1f}%".replace(".", ",")


def perubahan(kini, lalu):
    """Persentase perubahan; None bila tidak ada pembanding."""
    if kini is None or lalu is None or lalu == 0:
        return None
    return (kini - lalu) / abs(lalu) * 100


def ringkasan(df: pd.DataFrame, jumlah_hari: int, biaya_bulanan: float = 0) -> dict:
    pendapatan = float(df["Total Pendapatan"].sum())
    modal = float(df["Total Modal"].sum())
    kotor = pendapatan - modal
    transaksi = int(df["ID Transaksi"].nunique())
    # Biaya operasional diprorata per hari (rata-rata 30,44 hari per bulan).
    bersih = kotor - biaya_bulanan * jumlah_hari / 30.44 if biaya_bulanan > 0 else None
    return {
        "pendapatan": pendapatan, "modal": modal, "kotor": kotor, "bersih": bersih,
        "transaksi": transaksi, "unit": int(df["Jumlah Terjual"].sum()),
        "harian": pendapatan / max(jumlah_hari, 1),
        "nilai_transaksi": pendapatan / transaksi if transaksi else 0,
    }


def insight_otomatis(df: pd.DataFrame, kini: dict, lalu: dict | None) -> list[tuple[str, str]]:
    """Insight berbasis aturan dari data terfilter: (jenis, kalimat)."""
    hasil = []
    g = perubahan(kini["pendapatan"], lalu["pendapatan"]) if lalu else None
    if g is not None:
        arah = "naik" if g >= 0 else "turun"
        hasil.append(("baik" if g >= 0 else "buruk",
                      f"Pendapatan <b>{arah} {persen(abs(g))[1:]}</b> dibanding periode sebelumnya "
                      f"({rupiah(lalu['pendapatan'])} menjadi {rupiah(kini['pendapatan'])})."))
    p = df.groupby("Nama Produk")[["Total Pendapatan", "Total Keuntungan", "Jumlah Terjual"]].sum()
    laris = p["Jumlah Terjual"].idxmax()
    hasil.append(("info", f"Produk paling laris: <b>{laris}</b> (" + f"{p.loc[laris, 'Jumlah Terjual']:,.0f}".replace(",", ".") + " unit)."))
    untung = p["Total Keuntungan"].idxmax()
    porsi = p.loc[untung, "Total Keuntungan"] / kini["kotor"] * 100 if kini["kotor"] > 0 else 0
    hasil.append(("info", f"Penyumbang keuntungan kotor terbesar: <b>{untung}</b> "
                          f"({rupiah(p.loc[untung, 'Total Keuntungan'])}, {persen(porsi)[1:]} dari total)."))
    valid = df["Waktu Transaksi"].astype(str).str.match(r"^\d{1,2}:\d{2}")
    if valid.any():
        jam = df[valid].groupby(df.loc[valid, "Waktu Transaksi"].str.split(":").str[0].str.zfill(2))["Total Pendapatan"].sum().idxmax()
        hasil.append(("info", f"Pendapatan tertinggi terjadi pada pukul <b>{jam}.00–{jam}.59</b>."))
    return hasil


def stok_menipis(semua: pd.DataFrame, sampai: pd.Timestamp) -> pd.DataFrame:
    """Produk yang stoknya diperkirakan habis dalam 7 hari (laju jual 30 hari terakhir)."""
    d = semua[semua["Tanggal Transaksi"] <= sampai]
    if d.empty:
        return pd.DataFrame(columns=["Stok Akhir", "Sisa Hari"])
    terakhir = d.sort_values(["Tanggal Transaksi", "Waktu Transaksi", "ID Transaksi"]) \
                .groupby("Nama Produk")["Stok Akhir"].last()
    mulai = max(sampai - pd.Timedelta(days=29), d["Tanggal Transaksi"].min())
    laju = d[d["Tanggal Transaksi"] >= mulai].groupby("Nama Produk")["Jumlah Terjual"].sum() / ((sampai - mulai).days + 1)
    hasil = pd.DataFrame({"Stok Akhir": terakhir, "Sisa Hari": terakhir / laju}).dropna()
    return hasil[hasil["Sisa Hari"] <= 7].sort_values("Sisa Hari")
