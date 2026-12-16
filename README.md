---
title: Dashboard Analitik Ulasan WhatsApp Messenger
emoji: 📊
colorFrom: blue
colorTo: green
sdk: docker
app_port: 8501
pinned: false
---

# 📊 Dashboard Analitik Sentimen, Tren Kepuasan, dan Performa Rilis WhatsApp Messenger

Produk Data Interaktif untuk **Tugas 2** mata kuliah **Analisis Big Data** (Program Studi Teknik Informatika, Universitas Muhammadiyah Malang). Aplikasi ini mengolah jutaan ulasan pengguna aplikasi **WhatsApp Messenger** di Google Play Store menjadi dasbor analitik interaktif berbasis **DuckDB**, **Polars**, **Streamlit**, dan **Plotly**.

---

## Ringkasan Eksekutif & Temuan Utama

Aplikasi ini dirancang untuk membantu tim pengembang produk memantau kesehatan aplikasi secara *real-time* berdasarkan umpan balik pengguna berskala besar (± 5 juta baris ulasan):

1. **Dinamika Tren Temporal & Deteksi Anomali (IQR):** Menggunakan agregasi deret waktu DuckDB yang dipadukan dengan *rolling moving average* (3 periode) dan metode *Interquartile Range* (IQR) di Polars untuk mendeteksi secara otomatis periode terjadinya lonjakan ulasan negatif (bintang 1–2) pasca pembaruan aplikasi.
2. **Distribusi Rating & Karakteristik Keluhan:** Ulasan dengan skor rendah (bintang 1 dan 2) cenderung memiliki panjang karakter lebih rinci dan tingkat dukungan (*thumbs up*) lebih tinggi dibandingkan ulasan pujian singkat, sehingga efektif digunakan untuk memprioritaskan perbaikan *bug* krusial.
3. **Evaluasi Performa Antar Versi Rilis:** Perbandingan langsung antar versi rilis (`reviewCreatedVersion`) memudahkan identifikasi versi aplikasi yang paling stabil maupun versi yang mengalami penurunan skor kepuasan signifikan.

---

## Anggota Kelompok dan Peran

Identitas lengkap (nama, NIM, dan akun GitHub) tercantum pada [`identitas.md`](identitas.md). Pembagian peran dan kontribusi teknis tim:

| No | Nama | Akun GitHub | Peran / Kontribusi Utama |
|:--:|------|:-----------:|--------------------------|
| 1 | Fandy Rohman Sifa Aminulloh | `PanDiy2022` | Lead Architect, Data Pipeline (`data/README.md`), DuckDB & Polars Query Engine (`src/queries.py`), Containerization (`Dockerfile`) |
| 2 | Putra Maulana | `putra1210` | Identitas Tim (`identitas.md`), Dependency Management (`requirements.txt`), Frontend Streamlit & Visualisasi Plotly (`app.py`), CI/CD Validation (`.github/workflows/lint_check.yml`) |

---

## Tautan Produk Data

- **Live Dashboard (HuggingFace Spaces):** https://huggingface.co/spaces/sifaaminulloh/dashboard-ulasan-whatsapp
- **Direct Compute Runtime (Streamlit Community Cloud):** https://dashboard-ulasan-whatsapp-abd.streamlit.app
- **Video Demo (3–5 Menit):** `[Isi Link YouTube / Google Drive Video Demo setelah direkam]`

> **Catatan Arsitektur Deployment:** Karena HuggingFace Spaces membatasi runtime container Docker khusus untuk paket berbayar (PRO), mesin komputasi Python/DuckDB/Polars dijalankan secara penuh di **Streamlit Community Cloud** dan diintegrasikan langsung ke dalam **HuggingFace Spaces** publik di atas agar dapat diakses tanpa kendala oleh pengguna maupun penguji.

---

## Prasyarat dan Menjalankan Dashboard Secara Lokal

### 1. Menjalankan Langsung dengan Python (Lokal)

1. Unduh dataset Kaggle dari tautan pada [`data/README.md`](data/README.md) dan letakkan file `.csv` ke folder `data/raw/` (opsional: jika folder kosong, aplikasi otomatis membangkitkan 100.000 baris data sampel Parquet terstruktur).
2. Instal dependensi dan jalankan server Streamlit:
   ```bash
   pip install -r requirements.txt
   streamlit run app.py
   ```
3. Buka browser dan akses: `http://localhost:8501`

### 2. Menjalankan di Lingkungan Docker

```bash
docker build -t whatsapp-reviews-dashboard .
docker run -p 8501:8501 whatsapp-reviews-dashboard
```

---

## Struktur Folder Repositori

```text
.
├── .github/
│   └── workflows/
│       └── lint_check.yml       # Pemeriksaan otomatis GitHub Actions (Python compile & ruff)
├── data/
│   └── README.md                # Petunjuk pengunduhan dan skema dataset Kaggle 5M rows
├── docs/
│   └── architecture.md          # Dokumen Pitch & Arsitektur Data Product (Phase 1)
├── src/
│   └── queries.py               # Modul ekstraksi Parquet, kueri DuckDB, dan transformasi Polars
├── app.py                       # Skrip utama antarmuka interaktif Streamlit & grafik Plotly
├── Dockerfile                   # Konfigurasi container aplikasi
├── identitas.md                 # Nama, NIM, dan akun GitHub anggota kelompok
├── requirements.txt             # Daftar pustaka Python
└── README.md                    # Laporan utama proyek tim
```

---

## Pernyataan Penggunaan AI (AI Disclosure Statement)

Wajib diisi oleh seluruh kelompok:
- **Apakah menggunakan AI (ChatGPT / Claude / GitHub Copilot / LLM lain)?** Ya
- **Jika Ya, sebutkan alat yang digunakan:** Gemini
- **Komponen mana yang dibantu AI:** Penyusunan struktur kueri agregasi SQL DuckDB dan transformasi Polars (`src/queries.py`), perancangan tata letak antarmuka interaktif Streamlit dan grafik Plotly (`app.py`), penyesuaian izin container Docker (`Dockerfile`), perbaikan kompatibilitas CI/CD linter (`lint_check.yml`), serta penyusunan dokumentasi teknis.
- **Komitmen Tim:** Seluruh anggota tim memahami sepenuhnya kode yang diserahkan dan bertanggung jawab penuh atas integritas serta fungsionalitas aplikasi saat evaluasi/presentasi.
