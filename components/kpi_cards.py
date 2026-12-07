"""Kartu KPI dengan animasi counting-up."""
from html import escape

import streamlit as st

from components.styling import tema
from utils.calculations import persen


def tampilkan_kpi(kartu: list[dict], gelap: bool) -> None:
    """kartu: ikon, judul, nilai (None = belum tersedia), format ('rp'|'angka'|'persen'|'pct'),
    delta (None bila tanpa pembanding), banding, warna, catatan (opsional)."""
    t = tema(gelap)
    isi = ""
    for k in kartu:
        d = k.get("delta")
        if d is None and k.get("lencana") is False:
            lencana = ""
        elif d is None:
            lencana = '<span class="b netral">tanpa pembanding</span>'
        else:
            lencana = f'<span class="b {"naik" if d >= 0 else "turun"}">{"▲" if d >= 0 else "▼"} {persen(d)}</span>'
        if k["nilai"] is None:
            angka = '<div class="n kosong">Belum tersedia</div>'
        else:
            angka = f'<div class="n" data-v="{float(k["nilai"])}" data-f="{k["format"]}">…</div>'
        isi += (f'<div class="k" style="--w:{k["warna"]}"><div class="a"><span class="i">{k["ikon"]}</span>{lencana}</div>'
                f'<div class="j">{escape(k["judul"])}</div>{angka}<div class="s">{escape(k["banding"])}</div></div>')

    st.iframe(f"""<!doctype html><meta charset="utf-8"><style>
    body{{margin:0;font-family:"Source Sans Pro",system-ui,sans-serif;color:{t['teks']};background:transparent}}
    .g{{display:grid;grid-template-columns:repeat(4,minmax(0,1fr));gap:14px;padding:6px 3px}}
    .k{{height:150px;box-sizing:border-box;padding:14px 16px;border-radius:20px;border:1px solid {t['garis']};
      background:linear-gradient(145deg,color-mix(in srgb,var(--w) 20%,{t['solid']}),{t['solid']} 70%);
      border-top:4px solid var(--w);transition:.25s;animation:m .5s ease both}}
    .k:hover{{transform:translateY(-5px);box-shadow:0 12px 22px color-mix(in srgb,var(--w) 30%,transparent)}}
    @keyframes m{{from{{opacity:0;transform:translateY(10px)}}}}
    .a{{display:flex;justify-content:space-between;align-items:center}} .i{{font-size:24px}}
    .b{{font-size:12px;font-weight:700;border-radius:20px;padding:3px 9px}}
    .naik{{color:#1f9d6a;background:rgba(66,184,131,.16)}} .turun{{color:#e04b48;background:rgba(239,100,97,.16)}}
    .netral{{color:{t['redup']};background:rgba(128,128,128,.14)}}
    .j{{font-size:13px;color:{t['redup']};margin-top:8px}} .n{{font-size:clamp(17px,2vw,26px);font-weight:800;white-space:nowrap}}
    .kosong{{font-size:18px;color:{t['redup']}}} .s{{font-size:11.5px;color:{t['redup']};margin-top:3px}}
    @media(max-width:800px){{.g{{grid-template-columns:repeat(2,minmax(0,1fr))}}}}
    </style><div class="g">{isi}</div><script>
    const f=(v,m)=>m==="rp"?"Rp "+Math.round(v).toLocaleString("id-ID"):
      m==="pct"?v.toLocaleString("id-ID",{{minimumFractionDigits:1,maximumFractionDigits:1}})+"%":
      m==="persen"?(v>0?"+":"")+v.toLocaleString("id-ID",{{minimumFractionDigits:1,maximumFractionDigits:1}})+"%":
      Math.round(v).toLocaleString("id-ID");
    document.querySelectorAll("[data-v]").forEach(e=>{{const v=+e.dataset.v,m=e.dataset.f;let a;
      const s=t=>{{a??=t;const p=Math.min((t-a)/1100,1);e.textContent=f(v*(1-Math.pow(1-p,3)),m);if(p<1)requestAnimationFrame(s)}};
      requestAnimationFrame(s);setTimeout(()=>e.textContent=f(v,m),1300)}});
    const g=document.querySelector(".g");
    </script>""", height="content")
