import streamlit as st

from components.page_utils import mulai_halaman
from utils import ai_assistant as ai

ctx = mulai_halaman("🤖 AI Data Analyst", "Tanyakan apa saja tentang penjualan toko Anda dalam bahasa sehari-hari.")

CEPAT = [
    "Buatkan ringkasan eksekutif periode ini",
    "Produk apa yang paling laris?",
    "Produk mana yang margin keuntungannya rendah?",
    "Produk apa yang harus segera direstock?",
    "Bagaimana prediksi penjualan 30 hari ke depan?",
    "Kapan jam dan hari paling ramai?",
]

# ---------------------------------------------------------------- pengaturan
with st.expander("⚙️ Pengaturan AI", expanded=False):
    c1, c2 = st.columns(2)
    mode = c1.selectbox("Mesin jawaban", ["Otomatis", "Gemini", "Groq", "Mode lokal (tanpa API)"], key="mesin_ai")
    manual = c2.text_input("API key (opsional, hanya untuk sesi ini)", type="password", key="kunci_manual",
                           help="Atau isi GEMINI_API_KEY / GROQ_API_KEY di file .env. Kunci tidak disimpan.")
    kunci = {"Gemini": ai.ambil_kunci("GEMINI_API_KEY", manual if mode in ("Gemini", "Otomatis") else ""),
             "Groq": ai.ambil_kunci("GROQ_API_KEY", manual if mode == "Groq" else "")}
    st.caption(f"Gemini: {'🟢 kunci tersedia' if kunci['Gemini'] else '⚪ belum ada kunci'} · "
               f"Groq: {'🟢 kunci tersedia' if kunci['Groq'] else '⚪ belum ada kunci'}. "
               "Hanya **ringkasan angka hasil hitung Pandas** yang dikirim ke AI, bukan data transaksi mentah.")

if mode == "Mode lokal (tanpa API)":
    penyedia = None
elif mode in ("Gemini", "Groq"):
    penyedia = mode if kunci[mode] else None
else:
    penyedia = "Gemini" if kunci["Gemini"] else "Groq" if kunci["Groq"] else None

if penyedia:
    st.success(f"Terhubung ke **{penyedia}** (model {ai.MODEL_GEMINI if penyedia == 'Gemini' else ai.MODEL_GROQ}).")
else:
    st.info("Berjalan dalam **mode lokal**: jawaban dihitung langsung dari data dengan aturan. "
            "Tambahkan API key Gemini atau Groq di *Pengaturan AI* untuk analisis yang lebih bebas dan mendalam.")

konteks = ai.bangun_konteks(ctx.tanpa_tanggal, ctx.df, ctx.kini, ctx.lalu, ctx.mulai, ctx.selesai, ctx.opsi["biaya"])
with st.expander("🔍 Ringkasan data yang dikirim ke AI"):
    st.code(konteks, language="text")

# ---------------------------------------------------------------- percakapan
riwayat = st.session_state.setdefault("riwayat_ai", [])

st.markdown("**Pertanyaan cepat**")
kolom = st.columns(3)
for i, q in enumerate(CEPAT):
    if kolom[i % 3].button(q, key=f"cepat_{i}", width="stretch"):
        st.session_state.pertanyaan_cepat = q

if riwayat and st.button("🗑️ Hapus percakapan"):
    st.session_state.riwayat_ai = []
    st.rerun()

for m in riwayat:
    with st.chat_message(m["role"], avatar="🧑‍💼" if m["role"] == "user" else "🤖"):
        st.markdown(m["content"])
        if m.get("sumber"):
            st.caption(m["sumber"])

pertanyaan = st.chat_input("Tanyakan sesuatu, mis. 'Kenapa keuntungan bulan ini turun?'")
pertanyaan = st.session_state.pop("pertanyaan_cepat", None) or pertanyaan

if pertanyaan:
    with st.chat_message("user", avatar="🧑‍💼"):
        st.markdown(pertanyaan)
    with st.chat_message("assistant", avatar="🤖"):
        sumber = "Dijawab oleh mesin aturan lokal."
        with st.spinner("Menganalisis data..."):
            if penyedia:
                try:
                    jawaban = ai.tanya(penyedia, kunci[penyedia], pertanyaan, konteks, riwayat)
                    sumber = f"Dijawab oleh {penyedia}. AI dapat keliru; periksa angka penting pada halaman analisis."
                except ai.GalatAI as e:
                    st.warning(f"{e} Beralih ke mesin lokal.")
                    jawaban = ai.jawab_lokal(pertanyaan, ctx.tanpa_tanggal, ctx.df, ctx.kini, ctx.lalu, ctx.selesai)
            else:
                jawaban = ai.jawab_lokal(pertanyaan, ctx.tanpa_tanggal, ctx.df, ctx.kini, ctx.lalu, ctx.selesai)
        st.markdown(jawaban)
        st.caption(sumber)
    riwayat.append({"role": "user", "content": pertanyaan})
    riwayat.append({"role": "assistant", "content": jawaban, "sumber": sumber})
