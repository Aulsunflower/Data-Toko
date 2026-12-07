"""Palet warna dan CSS global (mode terang dan gelap)."""
import streamlit as st

UNGU, BIRU, TOSKA, ORANYE = "#7952B3", "#3987D9", "#21B6A8", "#FF9F43"
KUNING, MERAH, HIJAU = "#F6C85F", "#EF6461", "#42B883"
PALET = [UNGU, BIRU, TOSKA, ORANYE, KUNING, MERAH, HIJAU, "#B05FA8", "#5C6BC0", "#8D6E63", "#78909C"]


def tema(gelap: bool) -> dict:
    if gelap:
        return dict(latar="#12131C", kartu="rgba(33,35,52,.78)", teks="#ECEDF6", redup="#A4A8C0",
                    garis="rgba(255,255,255,.09)", solid="#212334")
    return dict(latar="#F5F6FA", kartu="rgba(255,255,255,.78)", teks="#232538", redup="#6B6F85",
                garis="rgba(121,82,179,.13)", solid="#FFFFFF")


def pasang_css(gelap: bool) -> None:
    t = tema(gelap)
    st.html(f"""<style>
    .stApp {{ color:{t['teks']}; background:
        radial-gradient(700px 420px at 8% 0%, rgba(121,82,179,.22), transparent 70%),
        radial-gradient(650px 420px at 100% 8%, rgba(33,182,168,.20), transparent 70%),
        radial-gradient(700px 500px at 60% 100%, rgba(255,159,67,.13), transparent 70%),
        {t['latar']}; }}
    [data-testid="stHeader"] {{ background:transparent; }}
    .stApp h1,.stApp h2,.stApp h3,.stApp h4,.stApp label,.stApp p,
    [data-testid="stSidebarNav"] span {{ color:{t['teks']}; }}
    .block-container {{ padding-top:2.2rem; max-width:1400px; animation:masuk .55s ease both; }}
    @keyframes masuk {{ from {{opacity:0; transform:translateY(12px)}} to {{opacity:1; transform:none}} }}
    [data-testid="stSidebar"] {{ background:{t['solid']}; border-right:1px solid {t['garis']}; }}
    [data-baseweb="select"]>div, [data-baseweb="input"], [data-baseweb="base-input"], input {{
        background:{t['solid']} !important; color:{t['teks']} !important; }}
    [data-testid="stDateInput"] div, [data-testid="stDateInput"] span, [data-testid="stNumberInput"] button,
    [data-testid="stExpander"] summary {{ background-color:{t['solid']} !important; color:{t['teks']} !important; }}
    [data-testid="stExpander"] summary p, [data-testid="stCaptionContainer"] p {{ color:{t['teks']}; }}
    .stButton button {{ background:{t['solid']}; border:1px solid {t['garis']}; border-radius:12px; transition:.2s; }}
    .stButton button p {{ font-size:12.5px; }} .stButton button {{ padding-left:4px; padding-right:4px; }}
    .stButton button:hover {{ border-color:{UNGU}; transform:translateY(-2px); }}
    [class*="st-key-panel"] {{ background:{t['kartu']}; border:1px solid {t['garis']}; border-radius:20px;
        padding:14px 16px; box-shadow:0 8px 28px rgba(35,37,56,.07); backdrop-filter:blur(12px); }}
    .hero {{ border-radius:24px; padding:26px 30px; margin-bottom:6px;
        background:linear-gradient(120deg,{UNGU},{BIRU},{TOSKA},{UNGU}); background-size:300% 100%;
        animation:geser 14s ease infinite; box-shadow:0 12px 32px rgba(121,82,179,.28); }}
    .hero h1,.hero p {{ color:#fff !important; margin:0; padding:0; }}
    @keyframes geser {{ 0%,100% {{background-position:0 50%}} 50% {{background-position:100% 50%}} }}
    .insight {{ border-left:5px solid {BIRU}; border-radius:12px; padding:10px 14px; margin:7px 0;
        background:{t['kartu']}; animation:notif .6s ease both; }}
    .insight.baik {{ border-color:{HIJAU}; }} .insight.buruk {{ border-color:{MERAH}; }}
    .insight.awas {{ border-color:{ORANYE}; }}
    @keyframes notif {{ from {{opacity:0; transform:translateX(24px)}} to {{opacity:1; transform:none}} }}
    @media (prefers-reduced-motion:reduce) {{ * {{animation:none !important}} }}
    </style>""")
