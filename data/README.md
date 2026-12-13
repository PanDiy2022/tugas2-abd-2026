# Panduan Dataset

## 1. Informasi Sumber Dataset
- **Nama Dataset:** WhatsApp Messenger Play Store Reviews (5M Rows)
- **Sumber Resmi:** https://www.kaggle.com/datasets/luthfimuthathohirin/whatsapp-messenger-play-store-reviews-5m-rows
- **Nama File Mentah:** `playstore_com.whatsapp_2026-05-20_12-10-41.csv`
- **Skala Data:** ± 5.000.000 baris ulasan (± 600+ MB dalam format CSV)

## 2. Struktur Kolom Utama

| Kolom | Tipe Data | Deskripsi |
|-------|-----------|-----------|
| `reviewId` | String | ID unik untuk setiap ulasan pengguna |
| `userName` | String | Nama pengguna pemberi ulasan |
| `content` | String | Teks isi ulasan pengguna |
| `score` | Integer | Skor penilaian aplikasi (skala 1 hingga 5) |
| `thumbsUpCount` | Integer | Jumlah pengguna lain yang menyukai ulasan tersebut |
| `reviewCreatedVersion` | String | Versi aplikasi WhatsApp saat ulasan ditulis |
| `at` | Timestamp | Waktu dan tanggal ulasan dikirim |
| `replyContent` | String | Isi balasan dari tim pengembang (jika ada) |
| `repliedAt` | Timestamp | Waktu dan tanggal balasan pengembang dikirim |

## 3. Cara Menyiapkan Dataset Secara Lokal
1. Unduh dataset dari tautan Kaggle di atas dan ekstrak file CSV-nya ke folder `data/raw/`.
2. Jalankan skrip pra-pemrosesan (`src/queries.py`) untuk membersihkan data dan mengonversinya menjadi format Apache Parquet terkompresi di `data/processed/whatsapp_reviews.parquet` agar kueri DuckDB berjalan cepat dan hemat memori.
3. **Catatan Git:** File mentah (`.csv`) maupun hasil konversi besar (`.parquet`) tidak diunggah langsung ke repositori GitHub karena melebihi batas ukuran file Git (100 MB).