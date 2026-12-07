"""Bagian yang dipakai bersama oleh semua halaman: konteks data, header, panel, dan kartu KPI."""
from types import SimpleNamespace

import pandas as pd
import streamlit as st

from utils.calculations import perubahan, ringkasan, rupiah
from utils.data_processor import jumlah_hari, periode_sebelumnya, saring
from utils.upload_handler import info_data

KONFIG = {"displaylogo": False, "scrollZoom": False}


def header(judul: str, deskripsi: str, mulai, selesai) -> None:
    sumber = st.session_state.get("sumber", "Data demo")
    st.html(f'<div class="hero"><h1>{judul}</h1><p style="font-size:17px">{deskripsi}</p>'
            f'<p style="opacity:.85">Periode {mulai:%d/%m/%Y} – {selesai:%d/%m/%Y} · {sumber}</p></div>')


def mulai_halaman(judul: str, deskripsi: str, butuh_data: bool = True) -> SimpleNamespace:
    """Siapkan konteks halaman: data semua, data terfilter, ringkasan periode ini dan sebelumnya."""
    semua, opsi = st.session_state.data, st.session_state.opsi
    mulai, selesai, f, gelap = opsi["mulai"], opsi["selesai"], opsi["filter"], opsi["gelap"]
    header(judul, deskripsi, mulai, selesai)
    df = saring(semua, f, mulai, selesai)
    if butuh_data and df.empty:
        st.info("Tidak ada transaksi untuk kombinasi filter ini. Perluas rentang tanggal atau tekan **Semua Data**.")
        st.stop()
    hari = jumlah_hari(f, mulai, selesai)
    kini = ringkasan(df, hari, opsi["biaya"]) if not df.empty else None
    df_lalu, m2, s2 = periode_sebelumnya(semua, f, mulai, selesai)
    lalu = ringkasan(df_lalu, (s2 - m2).days + 1, opsi["biaya"]) if df_lalu is not None and not df_lalu.empty else None
    # data dengan filter pilihan tetapi tanpa batas tanggal (untuk stok, prediksi, produk tak terjual)
    tanpa_tanggal = saring(semua, {k: v for k, v in f.items() if k not in ("tahun", "bulan")})
    return SimpleNamespace(semua=semua, df=df, opsi=opsi, mulai=mulai, selesai=selesai, f=f, gelap=gelap,
                           hari=hari, kini=kini, lalu=lalu, df_lalu=df_lalu, m2=m2, s2=s2,
                           tanpa_tanggal=tanpa_tanggal, info=info_data(semua))


def panel(kunci: str, judul: str, fig, tinggi=None) -> None:
    with st.container(key=f"panel_{kunci}"):
        st.markdown(f"#### {judul}")
        st.plotly_chart(fig, theme=None, width="stretch", config=KONFIG, key=f"g_{kunci}")


def kartu(ctx, ikon, judul, kunci, warna, fmt="rp") -> dict:
    """Kartu KPI dengan pembanding periode sebelumnya."""
    n = ctx.kini[kunci]
    p = ctx.lalu[kunci] if ctx.lalu else None
    if n is None:
        banding = "Isi biaya operasional di sidebar"
    elif p is None:
        banding = "Periode sebelumnya tidak tersedia"
    else:
        banding = "Sebelumnya: " + (rupiah(p) if fmt == "rp" else f"{p:,.0f}".replace(",", "."))
    return dict(ikon=ikon, judul=judul, nilai=n, format=fmt, warna=warna, banding=banding, delta=perubahan(n, p))


def kartu_bebas(ikon, judul, nilai, fmt, warna, banding="", delta=None) -> dict:
    return dict(ikon=ikon, judul=judul, nilai=nilai, format=fmt, warna=warna, banding=banding, delta=delta,
                lencana=delta is not None)


def tabel_rupiah(df: pd.DataFrame, kolom_rp=(), kolom_angka=(), kolom_persen=()):
    """Konfigurasi kolom st.dataframe dengan format Indonesia."""
    cfg = {}
    for k in kolom_rp:
        cfg[k] = st.column_config.NumberColumn(k, format="Rp %d")
    for k in kolom_angka:
        cfg[k] = st.column_config.NumberColumn(k, format="%d")
    for k in kolom_persen:
        cfg[k] = st.column_config.NumberColumn(k, format="%.1f%%")
    return cfg
