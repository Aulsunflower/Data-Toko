"""Grafik Plotly dengan gaya seragam."""
import numpy as np
import pandas as pd
import plotly.express as px
import plotly.graph_objects as go

from components.styling import BIRU, HIJAU, KUNING, MERAH, ORANYE, PALET, TOSKA, UNGU, tema

BULAN = ["Jan", "Feb", "Mar", "Apr", "Mei", "Jun", "Jul", "Agu", "Sep", "Okt", "Nov", "Des"]


def _gaya(fig, gelap: bool, tinggi: int = 360):
    t = tema(gelap)
    fig.update_layout(height=tinggi, margin=dict(l=70, r=16, t=36, b=48), separators=",.",
                      paper_bgcolor="rgba(0,0,0,0)", plot_bgcolor="rgba(0,0,0,0)",
                      font=dict(color=t["teks"]), hoverlabel=dict(bgcolor=t["solid"], font_color=t["teks"]),
                      legend=dict(orientation="h", y=1.12, x=0, title_text=""),
                      transition=dict(duration=600, easing="cubic-in-out"))
    fig.update_xaxes(gridcolor=t["garis"], zeroline=False, automargin=True)
    fig.update_yaxes(gridcolor=t["garis"], zeroline=False, automargin=True)
    return fig


def tren_harian(df, mulai, selesai, gelap):
    s = df.groupby("Tanggal Transaksi")["Total Pendapatan"].sum() \
          .reindex(pd.date_range(mulai, selesai), fill_value=0)
    fig = go.Figure(go.Scatter(x=s.index, y=s.values / 1e6, customdata=s.values, mode="lines+markers" if len(s) < 45 else "lines",
                               name="Pendapatan", fill="tozeroy", line=dict(color=UNGU, width=3, shape="spline", smoothing=.6),
                               fillcolor="rgba(121,82,179,.18)",
                               hovertemplate="%{x|%d-%m-%Y}<br>Rp %{customdata:,.0f}<extra></extra>"))
    fig.update_yaxes(title="Pendapatan (juta Rp)", rangemode="tozero")
    fig.update_xaxes(tickformat="%d/%m/%y")
    if len(s) <= 10:
        fig.update_xaxes(tickmode="array", tickvals=s.index, ticktext=[d.strftime("%d/%m/%y") for d in s.index])
    return _gaya(fig, gelap)


def bulanan(df, gelap):
    m = df.groupby(df["Tanggal Transaksi"].dt.to_period("M"))[["Total Pendapatan", "Total Modal", "Total Keuntungan"]].sum()
    label = [f"{BULAN[p.month - 1]} {p.year}" for p in m.index]
    fig = go.Figure()
    for kolom, nama, warna in [("Total Pendapatan", "Pendapatan", BIRU), ("Total Modal", "Modal", ORANYE),
                               ("Total Keuntungan", "Keuntungan Kotor", HIJAU)]:
        fig.add_bar(x=label, y=m[kolom] / 1e6, customdata=m[kolom], name=nama, marker_color=warna,
                    hovertemplate="%{x}<br>Rp %{customdata:,.0f}<extra>" + nama + "</extra>")
    fig.update_layout(barmode="group", barcornerradius=6)
    fig.update_yaxes(title="Juta Rp")
    return _gaya(fig, gelap)


def donat_kategori(df, gelap):
    k = df.groupby("Kategori Produk", as_index=False)["Total Pendapatan"].sum()
    fig = px.pie(k, names="Kategori Produk", values="Total Pendapatan", hole=.62, color_discrete_sequence=PALET)
    fig.update_traces(textinfo="percent", textposition="inside",
                      hovertemplate="%{label}<br>Rp %{value:,.0f}<br>%{percent}<extra></extra>")
    _gaya(fig, gelap, 380)
    return fig.update_layout(legend=dict(orientation="v", y=.5, x=1, yanchor="middle"))


def produk_terlaris(df, gelap):
    p = df.groupby("Nama Produk", as_index=False)["Jumlah Terjual"].sum().nlargest(8, "Jumlah Terjual").iloc[::-1]
    fig = px.bar(p, x="Jumlah Terjual", y="Nama Produk", orientation="h", color="Nama Produk",
                 color_discrete_sequence=PALET)
    fig.update_traces(hovertemplate="%{y}<br>%{x:,.0f} unit<extra></extra>")
    fig.update_layout(showlegend=False, barcornerradius=6)
    fig.update_xaxes(title="Unit terjual")
    fig.update_yaxes(title="")
    return _gaya(fig, gelap, 380)


# ====================================================================== halaman lanjutan

from utils.analytics import HARI  # noqa: E402

WARNA_STATUS = {"Habis": "#B71C1C", "Kritis": MERAH, "Menipis": ORANYE, "Aman": HIJAU,
                "Berlebih": BIRU, "Tidak Bergerak": "#78909C"}


def tren_periode(df, mulai, selesai, freq, gelap):
    """Pendapatan per hari/minggu/bulan; harian dilengkapi rata-rata bergerak 7 hari."""
    s = df.groupby("Tanggal Transaksi")["Total Pendapatan"].sum().reindex(pd.date_range(mulai, selesai), fill_value=0)
    fig = go.Figure()
    if freq == "Harian":
        fig.add_bar(x=s.index, y=s.values / 1e6, customdata=s.values, name="Pendapatan harian",
                    marker_color="rgba(57,135,217,.45)", hovertemplate="%{x|%d-%m-%Y}<br>Rp %{customdata:,.0f}<extra></extra>")
        if len(s) >= 7:
            ma = s.rolling(7, min_periods=1).mean()
            fig.add_scatter(x=ma.index, y=ma.values / 1e6, customdata=ma.values, name="Rata-rata 7 hari", mode="lines",
                            line=dict(color=UNGU, width=3, shape="spline"),
                            hovertemplate="%{x|%d-%m-%Y}<br>Rp %{customdata:,.0f}<extra>Rata-rata 7 hari</extra>")
    else:
        aturan = "W-SUN" if freq == "Mingguan" else "MS"
        r = s.resample(aturan, label="left", closed="left").sum() if freq == "Mingguan" else s.resample("MS").sum()
        fig.add_scatter(x=r.index, y=r.values / 1e6, customdata=r.values, name=f"Pendapatan {freq.lower()}",
                        mode="lines+markers", fill="tozeroy", line=dict(color=UNGU, width=3, shape="spline", smoothing=.6),
                        fillcolor="rgba(121,82,179,.18)",
                        hovertemplate="%{x|%d-%m-%Y}<br>Rp %{customdata:,.0f}<extra></extra>")
    fig.update_yaxes(title="Pendapatan (juta Rp)", rangemode="tozero")
    fig.update_xaxes(tickformat="%d/%m/%y")
    return _gaya(fig, gelap)


def tren_banding(df, df_lalu, mulai, selesai, m2, s2, gelap):
    """Periode ini dan periode sebelumnya disejajarkan menurut hari ke-n."""
    def seri(d, a, b):
        return d.groupby("Tanggal Transaksi")["Total Pendapatan"].sum().reindex(pd.date_range(a, b), fill_value=0)
    kini, lalu = seri(df, mulai, selesai), seri(df_lalu, m2, s2)
    n = min(len(kini), len(lalu))
    fig = go.Figure()
    for nama, s, warna, dash in [("Periode ini", kini, UNGU, "solid"), ("Periode sebelumnya", lalu, ORANYE, "dot")]:
        fig.add_scatter(x=list(range(1, n + 1)), y=s.cumsum().values[:n] / 1e6, name=nama, mode="lines",
                        line=dict(color=warna, width=3, dash=dash), customdata=s.cumsum().values[:n],
                        text=[d.strftime("%d/%m/%y") for d in s.index[:n]],
                        hovertemplate="Hari ke-%{x} (%{text})<br>Kumulatif Rp %{customdata:,.0f}<extra>" + nama + "</extra>")
    fig.update_xaxes(title="Hari ke-")
    fig.update_yaxes(title="Pendapatan kumulatif (juta Rp)", rangemode="tozero")
    return _gaya(fig, gelap)


def heatmap_hari_jam(df, gelap):
    d = df[df["Waktu Transaksi"].astype(str).str.match(r"^\d{1,2}:")].copy()
    d["jam"] = d["Waktu Transaksi"].str.split(":").str[0].astype(int)
    d["hari"] = d["Tanggal Transaksi"].dt.dayofweek
    p = d.pivot_table(index="hari", columns="jam", values="Total Pendapatan", aggfunc="sum", fill_value=0) \
         .reindex(index=range(7), fill_value=0)
    fig = go.Figure(go.Heatmap(z=p.values / 1e6, x=[f"{j:02d}.00" for j in p.columns], y=HARI, customdata=p.values,
                               colorscale=[[0, "rgba(121,82,179,.05)"], [1, UNGU]], xgap=3, ygap=3,
                               colorbar=dict(title="Juta Rp"),
                               hovertemplate="%{y} pukul %{x}<br>Rp %{customdata:,.0f}<extra></extra>"))
    fig.update_yaxes(autorange="reversed")
    return _gaya(fig, gelap, 340)


def per_hari_minggu(df, mulai, selesai, gelap):
    """Rata-rata pendapatan untuk tiap hari dalam seminggu."""
    s = df.groupby("Tanggal Transaksi")["Total Pendapatan"].sum().reindex(pd.date_range(mulai, selesai), fill_value=0)
    r = s.groupby(s.index.dayofweek).mean().reindex(range(7), fill_value=0)
    warna = [ORANYE if v == r.max() else BIRU for v in r.values]
    fig = go.Figure(go.Bar(x=HARI, y=r.values / 1e6, customdata=r.values, marker_color=warna,
                           hovertemplate="%{x}<br>Rata-rata Rp %{customdata:,.0f}<extra></extra>"))
    fig.update_layout(barcornerradius=6)
    fig.update_yaxes(title="Rata-rata (juta Rp)")
    return _gaya(fig, gelap, 340)


def donat(df, kolom, gelap, nilai="Total Pendapatan"):
    k = df.groupby(kolom, as_index=False)[nilai].sum()
    fig = px.pie(k, names=kolom, values=nilai, hole=.62, color_discrete_sequence=PALET)
    fig.update_traces(textinfo="percent", textposition="inside",
                      hovertemplate="%{label}<br>Rp %{value:,.0f}<br>%{percent}<extra></extra>")
    _gaya(fig, gelap, 340)
    return fig.update_layout(legend=dict(orientation="v", y=.5, x=1, yanchor="middle"))


def bar_kelompok(df, kolom, gelap, nilai="Total Pendapatan", judul_y="Pendapatan (juta Rp)"):
    k = df.groupby(kolom)[nilai].sum().sort_values(ascending=False)
    fig = go.Figure(go.Bar(x=k.index, y=k.values / 1e6, customdata=k.values, marker_color=PALET[:len(k)] if len(k) <= len(PALET) else UNGU,
                           hovertemplate="%{x}<br>Rp %{customdata:,.0f}<extra></extra>"))
    fig.update_layout(barcornerradius=6)
    fig.update_yaxes(title=judul_y)
    return _gaya(fig, gelap, 340)


def bar_produk(tabel, metrik, n, terbawah, gelap):
    """Peringkat produk berdasarkan metrik (Unit, Pendapatan, Keuntungan, Margin (%))."""
    t = tabel.sort_values(metrik, ascending=terbawah).head(n).iloc[::-1]
    persen = metrik.endswith("(%)")
    fig = go.Figure(go.Bar(x=t[metrik], y=t.index, orientation="h", marker_color=ORANYE if terbawah else UNGU,
                           hovertemplate="%{y}<br>" + ("%{x:,.1f}%" if persen else ("%{x:,.0f} unit" if metrik == "Unit" else "Rp %{x:,.0f}"))
                                         + "<extra></extra>"))
    fig.update_layout(barcornerradius=6)
    fig.update_xaxes(title={"Unit": "Unit terjual", "Margin (%)": "Margin (%)"}.get(metrik, f"{metrik} (Rp)"))
    fig.update_yaxes(title="")
    return _gaya(fig, gelap, max(300, 34 * len(t) + 90))


def pareto(tabel, gelap, n=20):
    t = tabel.head(n)
    kum = tabel["Kontribusi (%)"].cumsum().head(n)
    warna = {"A": HIJAU, "B": KUNING, "C": ORANYE}
    fig = go.Figure()
    fig.add_bar(x=t.index, y=t["Pendapatan"] / 1e6, customdata=t["Pendapatan"], marker_color=[warna[k] for k in t["Kelas ABC"]],
                name="Pendapatan", hovertemplate="%{x}<br>Rp %{customdata:,.0f}<extra></extra>")
    fig.add_scatter(x=t.index, y=kum.values, name="Kumulatif (%)", yaxis="y2", mode="lines+markers",
                    line=dict(color=UNGU, width=3), hovertemplate="%{x}<br>%{y:.1f}% kumulatif<extra></extra>")
    fig.update_layout(yaxis2=dict(overlaying="y", side="right", range=[0, 105], title="Kumulatif (%)", showgrid=False),
                      barcornerradius=6)
    fig.update_yaxes(title="Pendapatan (juta Rp)")
    fig.update_xaxes(tickangle=-35)
    return _gaya(fig, gelap, 420)


def sebar_produk(tabel, gelap):
    t = tabel.reset_index()
    fig = px.scatter(t, x="Unit", y="Margin (%)", size="Pendapatan", color="Kategori", hover_name="Nama Produk",
                     color_discrete_sequence=PALET, size_max=44)
    fig.add_vline(x=t["Unit"].median(), line_dash="dot", line_color="gray")
    fig.add_hline(y=t["Margin (%)"].median(), line_dash="dot", line_color="gray")
    fig.update_traces(hovertemplate="<b>%{hovertext}</b><br>%{x:,.0f} unit<br>Margin %{y:.1f}%<extra></extra>")
    fig.update_xaxes(title="Unit terjual")
    return _gaya(fig, gelap, 420)


def treemap_kategori(df, gelap):
    k = df.groupby(["Kategori Produk", "Nama Produk"], as_index=False)["Total Pendapatan"].sum()
    fig = px.treemap(k, path=["Kategori Produk", "Nama Produk"], values="Total Pendapatan", color_discrete_sequence=PALET)
    fig.update_traces(hovertemplate="%{label}<br>Rp %{value:,.0f}<extra></extra>", marker_cornerradius=6)
    return _gaya(fig, gelap, 420).update_layout(margin=dict(l=8, r=8, t=8, b=8))


def tren_produk(df, produk, metrik, gelap):
    kolom = {"Unit": "Jumlah Terjual", "Pendapatan": "Total Pendapatan", "Keuntungan": "Total Keuntungan"}[metrik]
    d = df[df["Nama Produk"].isin(produk)]
    rentang = (df["Tanggal Transaksi"].max() - df["Tanggal Transaksi"].min()).days
    aturan, nama = ("W-SUN", "minggu") if rentang <= 120 else ("MS", "bulan")
    p = d.pivot_table(index="Tanggal Transaksi", columns="Nama Produk", values=kolom, aggfunc="sum", fill_value=0)
    p = p.resample(aturan).sum()
    fig = go.Figure()
    for i, c in enumerate(p.columns):
        fig.add_scatter(x=p.index, y=p[c], name=c, mode="lines+markers", line=dict(color=PALET[i % len(PALET)], width=3, shape="spline"),
                        hovertemplate="%{x|%d-%m-%Y}<br>%{y:,.0f}<extra>" + c + "</extra>")
    fig.update_yaxes(title=f"{metrik} per {nama}", rangemode="tozero")
    return _gaya(fig, gelap, 380)


def waterfall(pendapatan, modal, biaya, gelap):
    nama = ["Pendapatan", "Modal", "Keuntungan Kotor"]
    ukuran = [pendapatan, -modal, 0]
    mode = ["absolute", "relative", "total"]
    if biaya is not None:
        nama += ["Biaya Operasional", "Keuntungan Bersih"]
        ukuran += [-biaya, 0]
        mode += ["relative", "total"]
    fig = go.Figure(go.Waterfall(x=nama, y=[u / 1e6 for u in ukuran], measure=mode,
                                 customdata=ukuran, text=None,
                                 increasing=dict(marker_color=HIJAU), decreasing=dict(marker_color=MERAH),
                                 totals=dict(marker_color=UNGU), connector=dict(line=dict(color="gray", dash="dot")),
                                 hovertemplate="%{x}<br>%{y:,.2f} juta Rp<extra></extra>"))
    fig.update_yaxes(title="Juta Rp")
    return _gaya(fig, gelap, 380)


def profit_bulanan_grafik(m, gelap):
    label = [f"{BULAN[p.month - 1]} {p.year}" for p in m.index]
    fig = go.Figure()
    fig.add_bar(x=label, y=m["Kotor"] / 1e6, customdata=m["Kotor"], name="Keuntungan kotor", marker_color=HIJAU,
                hovertemplate="%{x}<br>Rp %{customdata:,.0f}<extra>Kotor</extra>")
    if m["Bersih"].notna().any():
        fig.add_bar(x=label, y=m["Bersih"] / 1e6, customdata=m["Bersih"], name="Keuntungan bersih", marker_color=TOSKA,
                    hovertemplate="%{x}<br>Rp %{customdata:,.0f}<extra>Bersih</extra>")
    fig.add_scatter(x=label, y=m["Margin Kotor (%)"], name="Margin kotor (%)", yaxis="y2", mode="lines+markers",
                    line=dict(color=ORANYE, width=3), hovertemplate="%{x}<br>%{y:.1f}%<extra>Margin kotor</extra>")
    fig.update_layout(barmode="group", barcornerradius=6,
                      yaxis2=dict(overlaying="y", side="right", title="Margin (%)", showgrid=False, rangemode="tozero"))
    fig.update_yaxes(title="Juta Rp")
    return _gaya(fig, gelap, 380)


def margin_kategori(tabel_kat, gelap):
    t = tabel_kat.sort_values("Margin (%)")
    fig = go.Figure(go.Bar(x=t["Margin (%)"], y=t.index, orientation="h", marker_color=TOSKA,
                           hovertemplate="%{y}<br>Margin %{x:.1f}%<extra></extra>"))
    fig.update_layout(barcornerradius=6)
    fig.update_xaxes(title="Margin kotor (%)")
    fig.update_yaxes(title="")
    return _gaya(fig, gelap, max(300, 40 * len(t) + 90))


def status_stok(tabel, gelap, batas=60):
    t = tabel.copy()
    t["Tampil"] = t["Sisa Hari"].replace(np.inf, batas).clip(upper=batas)
    t = t.sort_values("Tampil", ascending=False)
    fig = go.Figure(go.Bar(x=t["Tampil"], y=t.index, orientation="h", marker_color=[WARNA_STATUS[s] for s in t["Status"]],
                           customdata=np.stack([t["Stok"], t["Status"]], axis=-1),
                           hovertemplate="%{y}<br>Stok %{customdata[0]:,.0f} unit<br>%{customdata[1]}<extra></extra>"))
    fig.add_vline(x=7, line_dash="dot", line_color=ORANYE)
    fig.add_vline(x=3, line_dash="dot", line_color=MERAH)
    fig.update_layout(barcornerradius=6)
    fig.update_xaxes(title=f"Perkiraan sisa hari (maks. {batas})")
    fig.update_yaxes(title="")
    return _gaya(fig, gelap, max(320, 30 * len(t) + 90))


def stok_masuk_keluar(df, gelap):
    m = df.groupby(df["Tanggal Transaksi"].dt.to_period("M")).agg(masuk=("Stok Masuk", "sum"), keluar=("Jumlah Terjual", "sum"))
    label = [f"{BULAN[p.month - 1]} {p.year}" for p in m.index]
    fig = go.Figure()
    fig.add_bar(x=label, y=m["masuk"], name="Stok masuk", marker_color=BIRU, hovertemplate="%{x}<br>%{y:,.0f} unit<extra>Masuk</extra>")
    fig.add_bar(x=label, y=m["keluar"], name="Terjual (keluar)", marker_color=ORANYE, hovertemplate="%{x}<br>%{y:,.0f} unit<extra>Keluar</extra>")
    fig.update_layout(barmode="group", barcornerradius=6)
    fig.update_yaxes(title="Unit")
    return _gaya(fig, gelap, 340)


def stok_harian_grafik(s, gelap):
    fig = go.Figure(go.Scatter(x=s.index, y=s.values, mode="lines", fill="tozeroy", line=dict(color=BIRU, width=3, shape="hv"),
                               fillcolor="rgba(57,135,217,.15)", hovertemplate="%{x|%d-%m-%Y}<br>%{y:,.0f} unit<extra></extra>"))
    fig.update_yaxes(title="Stok akhir (unit)", rangemode="tozero")
    fig.update_xaxes(tickformat="%d/%m/%y")
    return _gaya(fig, gelap, 320)


def grafik_prakiraan(riwayat, ramal, gelap, tampil_hari=90):
    r = riwayat.iloc[-tampil_hari:]
    fig = go.Figure()
    fig.add_scatter(x=r.index, y=r.values / 1e6, customdata=r.values, name="Aktual", mode="lines",
                    line=dict(color=UNGU, width=2.5), hovertemplate="%{x|%d-%m-%Y}<br>Rp %{customdata:,.0f}<extra>Aktual</extra>")
    fig.add_scatter(x=list(ramal.index) + list(ramal.index[::-1]), y=list(ramal["Atas"] / 1e6) + list(ramal["Bawah"][::-1] / 1e6),
                    fill="toself", fillcolor="rgba(255,159,67,.18)", line=dict(width=0), hoverinfo="skip", name="Rentang ±80%")
    fig.add_scatter(x=ramal.index, y=ramal["Perkiraan"] / 1e6, customdata=ramal["Perkiraan"], name="Prakiraan", mode="lines",
                    line=dict(color=ORANYE, width=3, dash="dash"), hovertemplate="%{x|%d-%m-%Y}<br>Rp %{customdata:,.0f}<extra>Prakiraan</extra>")
    fig.update_yaxes(title="Pendapatan harian (juta Rp)", rangemode="tozero")
    fig.update_xaxes(tickformat="%d/%m/%y")
    return _gaya(fig, gelap, 400)


def grafik_uji(nyata, ramal, gelap):
    fig = go.Figure()
    fig.add_scatter(x=nyata.index, y=nyata.values / 1e6, name="Kenyataan", mode="lines+markers", line=dict(color=UNGU, width=3))
    fig.add_scatter(x=ramal.index, y=ramal["Perkiraan"] / 1e6, name="Prakiraan model", mode="lines+markers",
                    line=dict(color=ORANYE, width=3, dash="dash"))
    fig.update_yaxes(title="Juta Rp", rangemode="tozero")
    fig.update_xaxes(tickformat="%d/%m")
    return _gaya(fig, gelap, 300)
