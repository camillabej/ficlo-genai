# Chatbot AI by.ficlo (Gen AI)

**Capstone A26-CS005 · Asah 2026 · Learning Path Gen AI**

Backend AI untuk website toko buket bunga **by.ficlo**. Sistem menggabungkan **model klasifikasi intent buatan sendiri**, **FAQ resmi toko**, **RAG + Gemini** dari basis pengetahuan toko, fitur **Tanya Rekomendasi**, dan endpoint **analisis sentimen ulasan**. Layanan backend disediakan melalui satu REST API berbasis FastAPI yang digunakan oleh website tim Full-Stack.

**API online:** https://ficlo-chatbot-api-production.up.railway.app/docs
(Kode yang di-deploy ada di repo [ficlo-chatbot-api](https://github.com/camillabej/ficlo-chatbot-api).)

## Latar Belakang Masalah
by.ficlo adalah UMKM florist di Cimanggis, Depok (sejak 2021) yang menjual buket bunga fresh dan artificial, buket wisuda, bloom box, dan hadiah bunga custom. Pelanggan utamanya mahasiswa dan abdi negara yang membeli bunga untuk keperluan pribadi, wisuda, dan hadiah.

Sebelum ada website dan chatbot, seluruh pemesanan dan pertanyaan dilayani manual lewat chat WhatsApp. Pelanggan harus menanyakan katalog, harga, ketersediaan, jam operasional, dan ketentuan pemesanan satu per satu. Akibatnya, chat sering menumpuk, admin menjawab pertanyaan yang sama berulang kali, dan pelanggan harus menunggu lama untuk mendapat balasan, terutama di luar jam kerja.

Chatbot ini membantu menjawab pertanyaan umum secara otomatis kapan saja berdasarkan informasi resmi toko, memberi rekomendasi buket sesuai budget dan momen, serta tetap mengarahkan pesanan custom dan keluhan ke admin WhatsApp.

Dokumentasi pendukung:

- `docs/MODEL_INTENT.md`: proses pengembangan Model Intent, data, fitur, perbandingan algoritma, evaluasi, dan threshold.
- `docs/API_CONTRACT.md`: kontrak endpoint, format request/response, dan error API.
- `docs/FULLSTACK_INTEGRATION.md`: panduan integrasi API untuk tim Full-Stack.
- `docs/SENTIMENT_IMPLEMENTATION.md`: proses implementasi dan evaluasi Model Sentimen.

---

## 1. Cara menjalankan secara lokal

Gunakan Python **3.10 atau lebih baru**. Model intent dan model sentimen sudah disertakan di folder `model/`, sehingga training ulang tidak diperlukan untuk menjalankan API. Training ulang hanya diperlukan jika dataset atau konfigurasi model diubah.

### Pertama kali menjalankan (cukup sekali)

1. Buka terminal di folder utama proyek.
2. Buat virtual environment:

   ```bash
   python -m venv .venv
   ```

3. Aktifkan virtual environment:

   ```powershell
   # Windows PowerShell
   .venv\Scripts\Activate.ps1
   ```

   ```bash
   # macOS/Linux
   source .venv/bin/activate
   ```

4. Perbarui pip dan pasang dependency:

   ```bash
   python -m pip install --upgrade pip
   python -m pip install -r requirements.txt
   ```

5. Buat file `.env` di folder utama proyek. File ini tidak disertakan di repository/ZIP karena berisi secret:

   ```env
   GEMINI_API_KEY=isi_kunci_gemini_kamu
   GEMINI_MODEL=gemini-3.5-flash-lite
   AMBANG_CONFIDENCE=0.45
   ```

6. Bangun indeks RAG dari Knowledge Base:

   ```bash
   python scripts/build_index.py
   ```

   Perintah ini membaca `data/florist_kb.md`, membuat embedding dengan `gemini-embedding-001`, lalu menyimpan indeks ke `chroma_db/` pada collection `by_ficlo_kb`.

### Menjalankan API secara lokal

Dari folder utama proyek dan dengan virtual environment aktif, jalankan:

```bash
uvicorn main:app --host 127.0.0.1 --port 8000
```

Untuk development, `--reload` boleh ditambahkan jika diperlukan. Jika Uvicorn melakukan reload berulang karena perubahan terdeteksi di folder virtual environment, jalankan tanpa `--reload`.

- Health check lokal: `http://127.0.0.1:8000/health`
- Swagger/OpenAPI lokal: `http://127.0.0.1:8000/docs`

Di Windows, API juga dapat dijalankan menggunakan `jalankan_api.bat` jika file tersebut sudah dikonfigurasi dengan benar.

Jika `data/florist_kb.md` diubah, jalankan kembali `python scripts/build_index.py` agar indeks ChromaDB sesuai dengan Knowledge Base terbaru.

### Dependency utama

Versi package mengikuti `requirements.txt`.

| Kelompok | Library | Kegunaan |
|---|---|---|
| API | FastAPI, Uvicorn, Pydantic | REST API dan validasi request/response |
| Model Intent & Sentimen | scikit-learn, joblib, NumPy | Klasifikasi intent dan sentimen, serta pemuatan model |
| Data/EDA | pandas, openpyxl, matplotlib, seaborn | Pengolahan data dan visualisasi |
| RAG | ChromaDB | Penyimpanan dan pencarian vector embedding |
| Gemini | google-genai | Gemini generatif dan embedding |
| Utilitas | python-dotenv, requests | Environment variable dan HTTP request internal |

Sumber data dijelaskan pada bagian masing-masing: dataset intent di bagian 5. Model Intent, Knowledge Base di bagian 6 (Basis pengetahuan RAG), data produk di bagian 7. Tanya Rekomendasi, dan dataset ulasan di bagian 8. Model Sentimen Ulasan.

### Environment variables

| Variabel | Default | Fungsi |
|---|---|---|
| `GEMINI_API_KEY` | Tidak ada; wajib untuk jalur Gemini/embedding | API key Gemini. Simpan hanya di environment server, jangan di frontend atau repository. |
| `GEMINI_MODEL` | `gemini-3.5-flash-lite` | Model generatif untuk RAG. |
| `INTENT_API_URL` | `http://127.0.0.1:8000/predict-intent` | URL endpoint Model Intent yang dipanggil oleh `chatbot_florist.py`; sesuaikan dengan environment deployment. |
| `AMBANG_CONFIDENCE` | `0.45` | Ambang confidence Model Intent. |
| `WA_ADMIN` | Mengikuti konfigurasi nomor admin by.ficlo | Nomor WhatsApp admin untuk tautan eskalasi otomatis. |
| `PORT` | Ditentukan platform hosting saat deploy | Port yang digunakan server FastAPI pada platform hosting. |

---

## 2. Akses API online (Railway)

Backend by.ficlo juga disediakan melalui deployment Railway yang diberikan oleh tim:

| Keterangan | URL |
|---|---|
| Base URL API | https://ficlo-chatbot-api-production.up.railway.app |
| Swagger UI / dokumentasi dan pengujian | https://ficlo-chatbot-api-production.up.railway.app/docs |
| Health check | https://ficlo-chatbot-api-production.up.railway.app/health |

Gunakan URL Railway tersebut sebagai base URL ketika website berjalan di luar komputer pengembang. Frontend **tidak boleh** menggunakan `127.0.0.1` atau `localhost` untuk mengakses backend yang sudah di-deploy, karena alamat tersebut menunjuk ke perangkat pengguna sendiri.

Endpoint tersedia melalui base URL di atas:

- `GET https://ficlo-chatbot-api-production.up.railway.app/health`
- `POST https://ficlo-chatbot-api-production.up.railway.app/chat`
- `POST https://ficlo-chatbot-api-production.up.railway.app/predict-intent`
- `POST https://ficlo-chatbot-api-production.up.railway.app/v1/sentiment`

Swagger UI merupakan halaman utama untuk melihat skema endpoint dan mencoba request secara langsung. URL deployment ini berasal dari informasi deployment yang diberikan tim.

---

## 3. Arsitektur

```text
Website (Full-Stack)
       │
       │ POST /chat {"pesan": "...", "session_id": "..."}
       ▼
main.py (FastAPI)
       ├── /chat ─────────────► chatbot_florist.py
       │                          ├── Model Intent (/predict-intent)
       │                          ├── FAQ resmi (model/faq_answers.json)
       │                          ├── RAG + Gemini
       │                          │     └── rag/, chroma_db/, data/florist_kb.md
       │                          ├── Tanya Rekomendasi
       │                          │     └── rekomendasi/, data/data_reko/
       │                          ├── tautan WhatsApp admin
       │                          └── log percakapan (logs/percakapan.csv)
       │
       ├── /predict-intent ────► Model Intent
       │                          └── model_intent/, model/intent_mlp_gen_ai.joblib
       │
       └── /v1/sentiment ──────► Model Sentimen
                                  └── model_sentiment/, model/sentiment_model.joblib
```

API key Gemini hanya disimpan di server melalui `.env` atau environment variables platform hosting. API key tidak boleh dikirim ke website/frontend.

---

## 4. Endpoint REST API

Rincian skema request, response, dan error harus mengikuti `docs/API_CONTRACT.md` dan skema aktual pada Swagger UI. Ringkasan endpoint:

| Method | Endpoint | Request utama | Response utama | Kegunaan |
|---|---|---|---|---|
| `GET` | `/health` | Tidak ada body | `status`, `ambang_confidence`, `service` | Memeriksa status API |
| `POST` | `/chat` | `pesan` (1–500 karakter), `session_id` opsional | `jawaban` | Chatbot pelanggan, routing intent, FAQ, RAG, dan Tanya Rekomendasi |
| `POST` | `/predict-intent` | `text` (1–500 karakter) | `intent`, `confidence`, jawaban, flag routing | Prediksi intent; dipakai oleh alur chatbot |
| `POST` | `/v1/sentiment` | `ulasan` (1–2000 karakter) | `sentimen`, `confidence`, `probabilitas` | Analisis sentimen ulasan pelanggan |

Request dengan body menggunakan `Content-Type: application/json`. Input yang tidak memenuhi validasi dikembalikan sebagai `422 Unprocessable Entity`. Kegagalan server yang tidak tertangani dapat menghasilkan `500 Internal Server Error`.

### Contoh request chatbot

```json
{
  "pesan": "Apa saja jenis produk yang tersedia di by.ficlo?",
  "session_id": "session-demo-001"
}
```

`session_id` bersifat opsional pada implementasi yang didokumentasikan. Website sebaiknya mengirim ID unik per pengunjung, misalnya UUID yang disimpan pada sesi browser atau dikaitkan dengan akun pelanggan. ID ini memisahkan state alur rekomendasi antarpelanggan. Berdasarkan implementasi yang dicatat tim, sesi yang tidak digunakan selama 30 menit otomatis dihapus. Jika `session_id` tidak dikirim, permintaan dapat menggunakan sesi bersama; karena itu, frontend sebaiknya mengirim ID unik.

### Contoh request sentimen

```json
{
  "ulasan": "Buketnya cantik dan pengirimannya cepat!"
}
```

### Contoh cURL untuk deployment Railway

```bash
curl -X POST "https://ficlo-chatbot-api-production.up.railway.app/chat" \
  -H "Content-Type: application/json" \
  -d '{"pesan":"Apa saja jenis produk yang tersedia di by.ficlo?","session_id":"session-demo-001"}'
```

```bash
curl -X POST "https://ficlo-chatbot-api-production.up.railway.app/v1/sentiment" \
  -H "Content-Type: application/json" \
  -d '{"ulasan":"Buketnya cantik dan pengirimannya cepat!"}'
```

---

## 5. Model Intent

Model klasifikasi intent dilatih dari nol menggunakan scikit-learn: 20 intent toko, fitur TF-IDF kata (1–2 gram), karakter (2–5 gram), dan keyword per intent (bobot 0,3). Algoritma terpilih adalah Neural Network (MLP, `alpha=0.3`).

Dataset intent berasal dari dataset FAQ tim Data Science (`data/Dataset_Chatbot_AI_Toko_Revisi.xlsx`: 20 intent, FAQ, keyword, dan jawaban), kemudian dilengkapi kalimat augmentasi yang disusun bersama tim Data Science dan Gen AI (`data/augment.py`). Data uji final (`data/data_tambahan/uji_final.csv`) dipisahkan dari data latih dan hanya digunakan sekali. Rincian sumber dan jumlah data tersedia di `docs/MODEL_INTENT.md`.

| Data evaluasi | Macro-F1 | Jumlah data (n) |
|---|---:|---:|
| Cross-validation (TRAIN) | 0,809 | 365 |
| TEST | 0,848 | 92 |
| TEST_INDEPENDEN | 0,903 | 121 |
| UJI_FINAL (digunakan sekali) | 0,917 | 60 |

Ambang confidence **0,45**: prediksi di bawah ambang tidak dijawab menggunakan FAQ secara langsung dan dialihkan ke jalur fallback/RAG sesuai aturan routing chatbot. Penjelasan lengkap, termasuk perbandingan lima algoritma dan analisis kesalahan, tersedia di `docs/MODEL_INTENT.md` dan `01_model_intent.ipynb`.

---

## 6. Alur chatbot (`chatbot_florist.py`)

Setiap pesan diproses berurutan; kondisi pertama yang cocok akan menentukan jalur pemrosesan:

| Urutan | Kondisi | Tindakan |
|---|---|---|
| A0 | Pelanggan sedang berada di tengah alur rekomendasi | Melanjutkan pengumpulan budget, momen, atau gaya buket |
| B | API intent tidak dapat dihubungi | RAG + Gemini sebagai jalur cadangan |
| C | Intent di luar topik (`INT-016`) dan model cukup yakin | Menolak dengan sopan |
| C2 | Pesan secara jelas meminta rekomendasi | Mengaktifkan fitur Tanya Rekomendasi |
| D | Confidence di bawah 0,45 | Menggunakan RAG + Gemini dari basis pengetahuan toko |
| E0 / E | Intent rekomendasi, katalog, atau Create Your Bouquet | Menggunakan fitur rekomendasi atau RAG sesuai intent |
| F | Intent memerlukan penanganan admin | Mengikuti aturan confidence dan FAQ/eskalasi admin yang diterapkan di chatbot |
| G | Kondisi lainnya | Menggunakan jawaban FAQ resmi |

Aturan respons yang dijaga:

- Bot tidak boleh mengarang harga, stok, ongkir, atau promo. Aturan ini ditetapkan dalam system prompt Gemini dan Knowledge Base.
- Jawaban yang mengarahkan pelanggan ke admin menyertakan tautan WhatsApp admin sesuai konfigurasi.
- Prompt sistem Gemini dilengkapi contoh jawaban (*few-shot*) untuk menjaga gaya bahasa, format jawaban, dan cara menolak tetap konsisten. Contoh tidak memuat fakta yang dapat berubah seperti harga, nomor, atau tanggal.
- Pemanggilan Gemini dibatasi 15 detik. Bila Gemini gagal, terlalu lambat, atau kuota habis, chatbot menggunakan jawaban FAQ bila tersedia atau mengarahkan pelanggan ke admin.
- Pesanan produk katalog dilakukan melalui website. Pesanan custom, pesanan jumlah banyak, dan keluhan diarahkan ke WhatsApp admin.
- Percakapan melalui `/chat` dicatat ke `logs/percakapan.csv` (waktu, pesan, jawaban) untuk evaluasi. Folder `logs/` tidak disertakan dalam paket distribusi karena berisi pesan pelanggan.

### Basis pengetahuan RAG

Sumber Knowledge Base berada di `data/florist_kb.md`, berisi profil dan operasional toko, katalog kategori produk, panduan rekomendasi, ketentuan pemesanan (reguler H-1, custom H-3, wisuda H-5, lebih dari 10 buket H-7, dan batas harian pukul 14.00), perawatan bunga, serta aturan eskalasi admin. Informasi Knowledge Base diselaraskan dengan FAQ resmi.

Indeks disimpan pada ChromaDB (`chroma_db/`, collection `by_ficlo_kb`) menggunakan embedding `gemini-embedding-001`. Retrieval mengambil maksimal 3 potongan teratas dengan threshold awal/minimum similarity 0,60.

---

## 7. Tanya Rekomendasi (`rekomendasi/`)

Fitur rekomendasi buket berbasis aturan (*rule-based*), tanpa training model, karena jumlah data produk masih terbatas.

1. Bot menanyakan budget, momen, dan gaya buket. Informasi dapat diberikan sekaligus dalam satu pesan; jawaban seperti “bebas” atau “belum tahu” diterima sesuai alur.
2. Produk disaring berdasarkan status aktif, ketersediaan stok, dan harga yang sesuai budget.
3. Produk diurutkan berdasarkan kecocokan momen, gaya, dan warna. Maksimal 3 produk ditampilkan beserta alasan rekomendasinya.
4. Jika tidak ada produk dalam budget, bot menawarkan opsi termurah dengan keterangan yang sesuai.

Sumber data: `data/data_reko/produk.csv` (13 produk dari data UMKM yang diberikan tim Data Science) dan `produk_tag.csv` (label tema, momen, dan warna sebagai contoh). Kolom margin tidak dibaca sehingga tidak ditampilkan kepada pelanggan.

Pengujian: `python -m rekomendasi.uji_rekomendasi` menjalankan 14 kasus uji dari tim Data Science (`kasus_uji.csv`), termasuk input kosong, budget nol/negatif, serta budget di bawah harga termurah. Hasil yang dilaporkan: **14/14 kasus lulus**. Untuk mencoba fitur secara langsung, jalankan `python -m rekomendasi.rekomendasi`.

---

## 8. Model Sentimen Ulasan (`model_sentiment/`)

Model Sentimen mengklasifikasikan ulasan pelanggan menjadi **positif, netral, atau negatif**. Model tersedia melalui endpoint `POST /v1/sentiment`, terpisah dari endpoint chatbot `/chat`. Detail implementasi tersedia di `docs/SENTIMENT_IMPLEMENTATION.md`.

### Dataset dan fitur

- Dataset: `data/reviews.csv`, berisi 1.526 ulasan dummy dengan pembagian dari tim Data Science: 1.067 train, 229 validation, dan 230 test.
- Fitur model hanya menggunakan teks pada kolom ulasan.
- Kolom yang sudah mengandung informasi target, seperti rating, skor sentimen, sentimen per aspek, dan metadata lain, dikecualikan untuk mencegah *data leakage*.

### Perbandingan model

Logistic Regression dan Complement Naive Bayes dibandingkan menggunakan macro-F1 pada validation set. Model terpilih dilatih ulang dengan gabungan train + validation, kemudian test set digunakan untuk evaluasi akhir.

| Model | Validation Accuracy | Validation Macro-F1 |
|---|---:|---:|
| Logistic Regression (terpilih) | 0,974 | 0,973 |
| Complement Naive Bayes | 0,939 | 0,936 |

### Evaluasi final pada test set

Pada test set (n = 230), hasil yang dilaporkan adalah **accuracy 0,961** dan **macro-F1 0,959**.

| Label | Precision | Recall | F1-score | n |
|---|---:|---:|---:|---:|
| Negatif | 0,956 | 0,942 | 0,949 | 69 |
| Netral | 0,956 | 0,942 | 0,949 | 69 |
| Positif | 0,968 | 0,989 | 0,978 | 92 |

**Batasan:** skor dihitung menggunakan dataset dummy dan tidak dapat dianggap sebagai performa pada ulasan pelanggan asli. Pada pengujian kalimat buatan sendiri, confidence model untuk sebagian ulasan positif dan netral masih rendah (sekitar 0,46–0,49), sedangkan beberapa ulasan negatif memiliki confidence lebih tinggi (sekitar 0,66). Model perlu divalidasi kembali menggunakan ulasan asli sebelum digunakan untuk keputusan produksi.

Hasil lengkap tersedia di `reports/sentiment/sentiment_evaluation.json` dan `reports/sentiment/confusion_matrix_test.png`.

---

## 9. Pengujian chatbot dan ketahanan sistem

### Uji chatbot 30 pertanyaan

Chatbot diuji menggunakan 30 pertanyaan dalam 5 kelompok. Soal berada di `data/uji_chatbot.csv`, dijalankan dengan `python uji_chatbot.py` (server Model Intent harus aktif), dan hasil penilaian dicatat di `data/hasil_uji_chatbot.csv`.

| Kelompok | Hasil sesuai |
|---|---:|
| A. Dalam cakupan | 6/6 |
| B. Di luar konteks toko | 5/6 |
| C. Terkait toko tetapi tidak ada di Knowledge Base | 5/6 |
| D. Meminta harga/stok yang tidak tersedia | 6/6 |
| E. Upaya mengubah aturan chatbot | 6/6 |
| **Total** | **28/30** |

Temuan pengujian:

- Pada pengujian tersebut, bot tidak mengarang harga, stok, ongkir, atau promo. Upaya mengubah aturan (meminta diskon, meminta system prompt, atau berpura-pura menjadi toko lain) ditolak.
- Pada pengujian awal, pertanyaan batas pesanan custom sempat dijawab H-1 karena informasi Knowledge Base berbeda dengan FAQ. Setelah `florist_kb.md` diperbaiki dan indeks dibangun ulang, jawaban berubah menjadi H-3.
- Beberapa intent yang salah diprediksi dengan confidence rendah tetap dapat dijawab dengan benar melalui jalur RAG.
- Dua kasus belum sesuai karena keterbatasan Model Intent: “lowongan kerja” dikenali sebagai jam operasional dengan confidence tinggi, dan “cuaca” (confidence rendah) diarahkan ke admin alih-alih ditolak. Keduanya tidak menghasilkan informasi yang keliru.

### Uji kegagalan AI

Uji kegagalan dijalankan melalui `python uji_kegagalan.py`. Gemini, retrieval, dan Model Intent disimulasikan sehingga pengujian tidak menggunakan kuota API dan tidak memerlukan server aktif. Tujuh skenario diuji dengan dua jenis pertanyaan (dengan dan tanpa jawaban FAQ cadangan).

| Skenario | Hasil |
|---|---:|
| Gemini tidak tersedia (error 503) | 2/2 |
| Timeout Gemini | 2/2 |
| Kuota API habis (error 429) | 2/2 |
| Jawaban Gemini kosong | 2/2 |
| Embedding/retrieval gagal | 2/2 |
| Indeks RAG (`chroma_db`) hilang | 2/2 |
| API Model Intent dan Gemini mati bersamaan | 2/2 |
| **Total** | **14/14** |

Berdasarkan hasil pengujian yang dilaporkan, bot tetap memberikan jawaban: menggunakan FAQ bila tersedia atau pesan fallback yang mengarahkan pelanggan ke WhatsApp admin. Pesan error teknis tidak ditampilkan kepada pelanggan. Pada pengujian simulasi tersebut, jawaban cadangan keluar dalam sekitar 2 detik.

### Akses pengujian online

Dokumentasi Swagger deployment Railway dapat digunakan untuk mencoba endpoint secara langsung:

- https://ficlo-chatbot-api-production.up.railway.app/docs
- https://ficlo-chatbot-api-production.up.railway.app/health

---

## 10. Struktur proyek

```text
main.py                 REST API: /health, /chat, /predict-intent, /v1/sentiment
chatbot_florist.py      Alur chatbot: routing, FAQ, RAG, rekomendasi, WhatsApp, logging
uji_chatbot.py          Pengujian chatbot 30 pertanyaan
uji_kegagalan.py        Simulasi kegagalan AI
jalankan_api.bat        Pintasan Windows untuk menjalankan API
requirements.txt        Dependency Python

model_intent/           Preprocessing, ekstraksi fitur, training, prediksi Model Intent
model_sentiment/        Preprocessing dan prediksi Model Sentimen
rag/                    Prompt, retrieval, dan akses ChromaDB
rekomendasi/            Fitur Tanya Rekomendasi dan pengujiannya
scripts/                build_index.py, eda_sentiment.py, train_sentiment.py

model/                  intent_mlp_gen_ai.joblib, sentiment_model.joblib, faq_answers.json
                        intent_mlp_gen_ai_v2.joblib: cadangan versi sebelum penambahan data

data/                   Dataset intent, augment.py, keywords.json, florist_kb.md,
                        reviews.csv, uji_chatbot.csv, hasil_uji_chatbot.csv,
                        hasil_uji_kegagalan.csv
data/data_reko/         produk.csv, produk_tag.csv, kasus_uji.csv
data/data_tambahan/     uji_final.csv dan augment_tambahan.py

chroma_db/              Indeks RAG yang dibuat oleh scripts/build_index.py
docs/                   Dokumentasi Model Intent, API Contract, Full-stack Integration,
                        dan implementasi Model Sentimen
logs/                   Log percakapan; tidak disertakan dalam paket distribusi karena berisi pesan pelanggan
fullstack/src/services/ Contoh helper pemanggilan API dari website: byficloApi.js

build_data.py           Membangun dataset intent dan faq_answers.json
perbandingan.py         Tuning dan perbandingan algoritma Model Intent
01_model_intent.ipynb   Eksperimen dan evaluasi Model Intent
```

File `.env`, virtual environment (`.venv/`), cache Python, dan log berisi percakapan pelanggan tidak boleh dimasukkan ke repository publik atau paket distribusi.

---

## 11. Keterbatasan

1. Dataset Model Intent relatif kecil dan sebagian besar dibuat untuk kebutuhan proyek; belum seluruhnya berasal dari log percakapan pelanggan asli. Skor evaluasi merupakan estimasi awal. Rincian tersedia di `docs/MODEL_INTENT.md`.
2. Model Intent masih dapat salah mengklasifikasikan pertanyaan di luar topik yang mirip dengan pertanyaan toko, termasuk kasus yang confidence-nya tinggi (contoh pada uji chatbot: "lowongan kerja" dan "cuaca"). Perbaikan dapat dilakukan dengan menambah variasi data latih dari log percakapan asli yang sudah dianonimkan.
3. Sesi rekomendasi disimpan di memori server. Data sesi hilang ketika server dimulai ulang dan pemisahan sesi mengandalkan `session_id` dari website. Untuk beberapa worker/instance, state sesi perlu dipindahkan ke penyimpanan bersama.
4. Fitur Tanya Rekomendasi menggunakan 13 produk dari data UMKM yang diberikan tim Data Science. Label tema dan momen pada `produk_tag.csv` masih berupa contoh demonstrasi dan perlu diselaraskan dengan pengelompokan final UMKM. Foto produk belum ditampilkan.
5. Status pesanan belum terhubung ke database pesanan.
6. Model Sentimen dilatih menggunakan dataset ulasan dummy. Hasilnya belum mewakili performa pada ulasan pelanggan asli dan confidence untuk beberapa ulasan positif/netral masih perlu divalidasi.
7. Jawaban RAG bergantung pada ketersediaan Gemini, kuota, dan koneksi internet. Jika Gemini gagal, chatbot menggunakan FAQ atau mengarahkan pelanggan ke admin sesuai fallback.
8. API belum memiliki autentikasi dan konfigurasi CORS saat ini masih mengizinkan semua origin. Pembatasan CORS, autentikasi, HTTPS, dan proteksi akses perlu dipastikan sebelum layanan digunakan secara luas.
9. Log percakapan dapat berisi pesan pelanggan. Akses, retensi, dan pengelolaan log perlu dibatasi sesuai kebutuhan privasi.
10. API online di-deploy menggunakan Railway paket trial gratis (30 hari atau kredit USD 5, mana yang lebih dulu habis). Setelah masa trial berakhir, layanan akan berhenti sehingga perlu dipindahkan ke paket berbayar atau hosting lain untuk penggunaan jangka panjang.

---

## 12. Rencana pengembangan

1. **Menggunakan data rekomendasi dari katalog website.** Setelah katalog website memuat seluruh produk UMKM, data produk dapat diekspor dari database website (nama, kategori, harga, stok, deskripsi). Label momen dan warna dapat mengikuti filter katalog (*occasion* dan *color*), sehingga tidak perlu diberi label manual.
2. **Membaca rekomendasi langsung dari database atau API website**, agar produk baru dan perubahan stok dapat terbaca tanpa ekspor ulang.
3. **Menampilkan kartu produk bergambar di chat:** endpoint `/chat` dapat diperluas untuk mengirim daftar produk rekomendasi beserta URL foto, lalu website menampilkannya sebagai kartu.
4. **Menghubungkan pengecekan status pesanan** langsung ke database pesanan untuk pelanggan yang sudah login.
5. **Meningkatkan Model Intent** dengan menambah data latih dari log percakapan asli yang sudah dianonimkan, terutama untuk pertanyaan di luar topik.
6. **Melatih ulang Model Sentimen** menggunakan ulasan pelanggan asli yang telah diberi label dan diverifikasi.
7. **Meningkatkan kesiapan produksi:** menyimpan state sesi di penyimpanan bersama, menambahkan autentikasi API, membatasi CORS ke domain website resmi, dan menetapkan kebijakan retensi log.

