# DataKita AI
Ubah Data Penjualan Menjadi Keputusan Bisnis!

## Menjalankan (Python 3.10+)
    python -m venv .venv
    .venv\Scripts\activate          # Windows
    source .venv/bin/activate       # macOS/Linux
    pip install -r requirements.txt
    streamlit run app.py

## Halaman
| Menu | Isi |
|---|---|
| Beranda | KPI utama, tren, insight otomatis, 4 grafik ringkas |
| Unggah Data | Unggah CSV/Excel, pemetaan kolom otomatis, validasi, pembersihan, template CSV |
| Dashboard Penjualan | 8 KPI, tren harian/mingguan/bulanan, perbandingan periode, hari & jam sibuk, metode bayar, kasir, tabel transaksi |
| Analisis Produk | Peringkat, ABC/Pareto, volume vs margin, treemap, tren produk, rekomendasi |
| Analisis Keuntungan | Waterfall, margin per bulan/kategori/produk, titik impas, simulasi harga |
| Analisis Stok | Status stok, sisa hari, saran restock, nilai persediaan, stok mati |
| Prediksi Penjualan | Prakiraan 7-90 hari + rentang, skenario, kebutuhan unit per produk, uji akurasi |
| AI Data Analyst | Tanya-jawab data. Gemini/Groq bila ada API key, mesin aturan lokal bila tidak |
| Laporan | Unduh PDF, Excel (multi-sheet), HTML siap cetak, CSV |

## Unggah data sendiri
Buka menu **Unggah Data**. Kolom wajib: `Tanggal Transaksi`, `Nama Produk`, `Jumlah Terjual`, dan
`Harga Jual` (atau `Total Pendapatan`). Kolom lain bersifat pilihan; semakin lengkap, semakin banyak analisis
yang aktif (modal -> keuntungan, stok -> analisis stok, waktu -> jam sibuk). Nama kolom tidak harus persis sama
karena bisa dipetakan manual. Pemisah koma/titik koma/tab, angka `Rp 1.250.000`, dan tanggal `31/12/2026`
dikenali otomatis. Data hanya hidup di sesi browser dan tidak disimpan. Tombol **Kembali ke data demo** ada di halaman yang sama.

## AI Data Analyst
Salin `.env.example` menjadi `.env` lalu isi `GEMINI_API_KEY` atau `GROQ_API_KEY` (atau tempel di Pengaturan AI pada halaman).
Hanya ringkasan angka hasil hitung Pandas yang dikirim ke AI, bukan baris transaksi. Nama model dapat diganti lewat
`GEMINI_MODEL` / `GROQ_MODEL` bila model bawaan sudah dihentikan penyedianya. Tanpa kunci, halaman tetap berfungsi dalam mode lokal.

## Arsitektur
    Data (demo / unggahan) -> utils (validasi, filter, perhitungan)
        -> components (sidebar, KPI, grafik, gaya) -> pages
    AI: Pandas menghitung ringkasan -> hanya ringkasan dikirim ke Gemini/Groq

## Struktur
    app.py                      navigasi, pemilihan sumber data, filter global
    pages/1..9_*.py             sembilan halaman
    components/                 styling, sidebar, kpi_cards, charts, page_utils
    utils/data_loader.py        data demo
    utils/upload_handler.py     baca, petakan, validasi data unggahan
    utils/data_processor.py     filter dan periode pembanding
    utils/calculations.py       KPI dan insight
    utils/analytics.py          produk, keuntungan, stok
    utils/forecasting.py        prakiraan (tren teredam x musiman mingguan, NumPy)
    utils/ai_assistant.py       ringkasan untuk AI, Gemini/Groq, mesin lokal
    utils/report_generator.py   PDF, Excel, HTML
    data/                       demo_penjualan.csv (dibuat otomatis, berakhir hari ini)

## Catatan perhitungan
Keuntungan kotor = pendapatan - modal. Keuntungan bersih hanya dihitung bila biaya operasional diisi
(diprorata per hari, 30,44 hari per bulan). Pada data unggahan, "Hari Ini" berarti tanggal transaksi terakhir.
Prakiraan adalah perkiraan statistik dan tidak mengetahui hari raya, promosi, atau perubahan harga.
