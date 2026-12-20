# Chatbot AI by.ficlo – Model Klasifikasi Intent (Gen AI)

Capstone A26-CS005 · Peran: Gen AI (model intent) · Bekerja sama dengan tim Data Science (dataset dan keyword) dan Full-Stack (aplikasi web).

Proyek ini membangun **model klasifikasi intent buatan sendiri** untuk chatbot toko buket bunga by.ficlo, beserta **REST API (FastAPI)** agar model bisa dipakai oleh sistem chatbot dan aplikasi web.

---

## Cara menjalankan API (untuk web)

Butuh Python 3.10 atau lebih baru. Model sudah disertakan di `model/intent_mlp_gen_ai.joblib`, jadi **tidak perlu melatih ulang**.

**Windows (paling mudah):** klik dua kali `jalankan_api.bat`. File ini otomatis membuat environment dan memasang library saat pertama kali, lalu menjalankan API.

**Manual (semua sistem operasi):**

Pertama kali (cukup sekali):
1. Buka terminal di folder proyek ini.
2. Buat environment: `python -m venv .venv`
3. Aktifkan: `.venv\Scripts\activate` (Mac/Linux: `source .venv/bin/activate`)
4. Pasang library: `pip install -r requirements.txt`

Setiap kali mau menjalankan:
1. Aktifkan environment seperti di atas.
2. Jalankan: `uvicorn main:app --reload`
3. Cek di browser: `http://127.0.0.1:8000/health`. Kalau muncul `"status": "ok"`, API sudah jalan.
4. Coba lewat `http://127.0.0.1:8000/docs`.

Biarkan terminal tetap terbuka selama chatbot atau web dipakai. Cara memanggil API ada di bagian 9. Untuk melatih ulang model, lihat bagian 10.

---

## 1. Masalah yang diselesaikan

**Pengguna sasaran.**
1. Pelanggan toko buket bunga **by.ficlo** yang bertanya seputar produk, pemesanan, pembayaran, pengiriman, dan status pesanan.
2. Pemilik/admin toko yang membalas pertanyaan tersebut.

**Kondisi sebelum ada solusi.** Pertanyaan pelanggan dibalas admin secara manual satu per satu lewat WhatsApp. Akibatnya admin harus mengulang jawaban yang sama, dan pelanggan menunggu bila admin sedang sibuk atau toko tutup.

**Solusi.** Model membaca pertanyaan pelanggan, menentukan **maksud (intent)**-nya dari 20 kategori, lalu memberi *confidence* (seberapa yakin). Dari situ chatbot bisa:
- menjawab dari FAQ resmi toko bila model yakin,
- menolak dengan sopan pertanyaan di luar topik toko (intent INT-016),
- mengalihkan ke admin bila model tidak yakin.

## 2. Pembagian peran

| Komponen | Peran | Dibuat oleh |
|---|---|---|
| Dataset awal (FAQ per intent), keyword per intent, teks jawaban | Data dasar | Tim Data Science |
| **Model intent (MLP) dan seluruh kode preprocessing, fitur, pelatihan, perbandingan, ambang** | **Model AI utama** | **Gen AI (model intent)** |
| REST API model (FastAPI): `/predict-intent`, `/health` | Penyajian model | Gen AI (model intent) |
| Sistem chatbot (alur percakapan, fitur generatif lewat API LLM) | Fitur tambahan, bukan pengganti model utama | Gen AI (sistem chatbot) |
| Aplikasi web | Antarmuka pelanggan | Tim Full-Stack |

**Model utama dilatih dari nol** (inisialisasi acak) pada data intent memakai scikit-learn. Tidak dipakai model pretrained, embedding siap pakai, AutoML, API LLM sebagai pengganti model, maupun fork repositori orang lain.

## 3. Data

| Berkas | Isi | Sumber |
|---|---|---|
| `data/Dataset_Chatbot_AI_Toko_Revisi.xlsx` | Dataset revisi: 20 intent, FAQ, keyword, jawaban | Tim Data Science |
| `data/augment.py` | Kalimat latih tambahan, kalimat uji sulit (`HARD`), dan pertanyaan di luar cakupan (`UNCOVERED`) | **gabungan dari DS dan AI** |
| `data/intent_dataset.csv` | Data akhir hasil `build_data.py` | Gabungan keduanya |
| `data/keywords.json` | Kata kunci per intent | Tim Data Science |
| `model/faq_answers.json` | Jawaban per intent dan `FALLBACK` | Tim Data Science |

**Jumlah data akhir (590 kalimat, 20 intent):**

| Bagian | Jumlah | Fungsi |
|---|---|---|
| TRAIN | 365 (12–24 per intent) | Melatih dan memilih model (cross-validation) |
| TEST | 92 | Hanya dilaporkan (potongan acak 20%, stratified) |
| TEST_INDEPENDEN | 121 (6–7 per intent) | Hanya dilaporkan (kalimat parafrase dengan gaya berbeda) |
| PROBE_FALLBACK | 12 | Menentukan ambang (pertanyaan toko yang tidak ada di FAQ) |

**Penanganan ketidakseimbangan data.** Jumlah kalimat latih tiap intent tidak sama, yaitu antara 12 sampai 24 kalimat. Perbedaannya tidak terlalu besar, tetapi tetap ditangani dengan cara berikut:
1. Data dibagi secara stratified, sehingga setiap intent tetap terwakili di data latih dan data uji.
2. Metrik utama yang dipakai adalah macro-F1, agar setiap intent dinilai sama penting, termasuk intent yang datanya sedikit.
3. Kalimat augmentasi ditambah dan diperbaiki, termasuk 87 kalimat latih baru yang terutama untuk intent dengan hasil paling lemah (INT-016, INT-006, INT-011, dan INT-009).
4. Nilai F1 tiap intent dicatat di bagian 7 untuk melihat intent mana yang masih lemah.

**Asal kalimat, dijelaskan apa adanya.** Sekitar 100 kalimat berasal dari variasi pertanyaan di FAQ Excel tim Data Science. **Sebagian besar sisanya (sekitar 78% dari kalimat latih dan TEST) adalah kalimat augmentasi yang kami tulis gabungan dari DS dan AI**, bukan log chat pelanggan asli. TEST_INDEPENDEN dan PROBE juga disusun sendiri. Akibatnya semua skor di bawah adalah **perkiraan awal**, bukan jaminan performa pada pengguna sungguhan.

**Pencegahan kebocoran data.** `build_data.py` membuang kalimat dobel setelah dinormalisasi, membuang dari pool latih setiap kalimat yang sama dengan kalimat uji, dan memeriksa tidak ada kalimat yang sama dengan label berbeda. Pemeriksaan di notebook: tidak ada kalimat TEST/TEST_INDEPENDEN/PROBE yang sama dengan kalimat TRAIN. Kalimat TEST dan TEST_INDEPENDEN tidak dipakai memilih fitur, algoritma, maupun hyperparameter (satu pengecualian dijelaskan di bagian 5).

**Penambahan data tahap kedua.** Setelah evaluasi awal, ditambahkan 87 kalimat latih (terutama untuk INT-016, INT-006, INT-011, INT-009) karena intent itu paling lemah di cross-validation. Karena kalimat tambahan ditulis setelah melihat jenis kesalahan di TEST_INDEPENDEN, skor TEST_INDEPENDEN setelahnya **sedikit optimis**. Karena itu disiapkan `uji_final.csv` (60 kalimat baru, 3 per intent) yang dirancang dipakai **sekali** di akhir. Hasilnya: akurasi 0,917 dan macro-F1 0,917 pada 60 kalimat. Pada ambang 0,45 bot menjawab sendiri 76,7% kalimat dengan akurasi 0,978, dan sisanya dialihkan ke admin. Skornya sejalan dengan TEST_INDEPENDEN (0,901 / 0,903), sehingga tidak ada tanda bahwa kenaikan skor sebelumnya hanya karena model terlalu cocok dengan data yang sudah pernah dilihat. Setelah uji ini model, data, dan ambang tidak diubah lagi.

Hasil evaluasi awal sebelum penambahan tetap dilaporkan (tabel di bagian 7), dan cadangan datanya disimpan sebagai `augment_v2.py`, `intent_dataset_v2.csv`, serta `intent_mlp_gen_ai_v2.joblib`. Setelah penambahan ini tidak ada augmentasi atau penyetelan tambahan yang dilakukan berdasarkan skor.

**Library:** Python, scikit-learn, pandas, numpy, joblib, openpyxl, matplotlib, seaborn, FastAPI, uvicorn (versi di `requirements.txt`).

## 4. Preprocessing (`model_intent/preprocessing.py`)

Huruf kecil · nomor pesanan (`BF-...`) menjadi token `kodepesanan` · nominal uang menjadi `nominal` · format jam (`14.00`) menjadi `jamangka` · angka lain menjadi `angka` · huruf berulang dirapikan (`halooo` → `halo`) · tanda baca dan simbol dibuang · kamus bahasa tidak baku (`ga` → `tidak`, `brp` → `berapa`, `udh` → `sudah`, `ongkos` → `ongkir`, dan seterusnya).

## 5. Ekstraksi fitur (`model_intent/feature_extraction.py`)

Enam konfigurasi fitur dibandingkan dengan Logistic Regression (C = 10) sebagai nilai awal. Metrik utama: **macro-F1** (setiap intent berbobot sama). Validasi: 5-fold stratified cross-validation pada TRAIN.

| Kode | Fitur | CV | TEST | TEST_INDEP |
|---|---|---|---|---|
| A | TF-IDF kata mentah | 0,720 | 0,795 | 0,849 |
| B | + normalisasi | 0,750 | 0,774 | 0,868 |
| C | + n-gram kata 1–2 | 0,703 | 0,752 | 0,838 |
| D | TF-IDF karakter 2–5 | 0,742 | 0,838 | 0,884 |
| E | kata 1–2 + karakter 2–5 | 0,729 | 0,810 | 0,868 |
| **F** | **E + keyword per intent** | **0,799** | 0,845 | 0,830 |

Fitur **F** memiliki CV tertinggi. Fitur keyword berupa satu kolom per intent berisi jumlah kata kunci intent itu yang muncul di kalimat.

**Bobot fitur keyword.** Dengan bobot penuh (1,0), skor CV dan TEST tinggi tetapi skor TEST_INDEPENDEN turun (0,830). Penyebabnya: keyword dari DS banyak yang terlalu umum, dan keyword disusun dari kalimat yang mirip dengan data latih sehingga CV/TEST lebih optimis. Karena itu bobot keyword diperkecil:

| Bobot keyword | CV | TEST | TEST_INDEP |
|---|---|---|---|
| tanpa keyword (E) | 0,729 | 0,810 | 0,868 |
| 0,1 | 0,748 | 0,823 | 0,894 |
| 0,2 | 0,786 | 0,839 | 0,903 |
| **0,3 (dipakai)** | 0,802 | 0,838 | 0,903 |
| 0,5 | 0,822 | 0,859 | 0,894 |
| 1,0 | 0,799 | 0,845 | 0,830 |

**Catatan kejujuran:** bobot 0,3 ditetapkan pada versi data sebelumnya dengan memakai TEST_INDEPENDEN sebagai batas aman, yaitu **setelah** melihat hasil, sehingga ini satu-satunya keputusan yang tidak murni dari CV. Pada data terbaru CV tertinggi ada di bobot 0,5, tetapi bobot 0,3 **dipertahankan** agar konsisten dan karena TEST_INDEPENDEN lebih baik. Bobot tidak disetel ulang setelah penambahan data.

Pencarian nilai C untuk Logistic Regression (fitur F, bobot 0,3): C = 0,1 / 0,3 / 1 / 3 / 10 / 30 / 100 memberi CV 0,462 / 0,746 / 0,774 / 0,787 / 0,802 / 0,804 / 0,805. Dari C = 10 ke atas hasilnya datar (selisih < 0,01), sehingga dipilih nilai terkecil, yaitu 10.

## 6. Perbandingan algoritma (`model_intent/perbandingan.py`)

Fitur F (bobot keyword 0,3), data, split, dan metrik sama. Lima algoritma: Naive Bayes, SVM linear, Logistic Regression, Random Forest, dan Neural Network (MLP). Seluruhnya dilatih dari nol dengan scikit-learn.

**Aturan pemilihan (ditetapkan sebelum melihat skor TEST):**
1. Tiap algoritma disetel ringan dengan GridSearchCV pada TRAIN (CV macro-F1). Bila beberapa nilai hyperparameter berjarak kurang dari 0,01 dari yang tertinggi, dipilih yang paling sederhana.
2. Model akhir dipilih dari algoritma yang punya probabilitas (`predict_proba`, karena chatbot memerlukan confidence untuk ambang), dengan **CV tertinggi**. Untuk MLP yang bergantung pada seed, CV dihitung sebagai rata-rata 5 seed.
3. Skor TEST dan TEST_INDEPENDEN hanya dilaporkan.

**Tabel 1 – pengaturan bawaan scikit-learn**

| Algoritma | CV | TEST | TEST_INDEP |
|---|---|---|---|
| Naive Bayes | 0,758 | 0,800 | 0,820 |
| SVM (linear) | 0,799 | 0,870 | 0,902 |
| Logistic Regression | 0,774 | 0,830 | 0,857 |
| Random Forest | 0,700 | 0,682 | 0,789 |
| Neural Network (MLP) | 0,764 | 0,800 | 0,853 |

**Tabel 2 – setelah tuning**

| Algoritma | Pengaturan terpilih | CV | TEST | TEST_INDEP |
|---|---|---|---|---|
| Naive Bayes | alpha = 3 | 0,763 | 0,814 | 0,830 |
| Logistic Regression | C = 10 | 0,802 | 0,838 | 0,903 |
| SVM (linear) | C = 3 | 0,804 | 0,868 | 0,894 |
| Random Forest | max_depth = 20 | 0,707 | 0,731 | 0,713 |
| **Neural Network (MLP)** | **alpha = 0,3** | **0,811** | 0,848 | 0,903 |

**Pengaruh tuning** (Tabel 2 dikurangi Tabel 1, macro-F1): MLP +0,047 (CV), +0,048 (TEST), +0,050 (TEST_INDEP); Logistic Regression +0,028 / +0,008 / +0,046; Naive Bayes +0,005 / +0,014 / +0,010; SVM +0,005 / −0,002 / −0,008; Random Forest +0,007 / +0,049 / −0,076. MLP paling diuntungkan karena pengaturan bawaannya hampir tanpa regularisasi.

**Model terpilih: Neural Network (MLP), fitur F, alpha = 0,3.**
- CV tertinggi di antara model yang punya probabilitas (rata-rata 5 seed: 0,809).
- SVM (CV 0,804) tidak dipilih karena `LinearSVC` tidak menghasilkan probabilitas tanpa kalibrasi tambahan.
- **Stabilitas MLP (5 seed):** CV 0,809 ± 0,004, TEST 0,842 ± 0,017, TEST_INDEP 0,908 ± 0,004.
- **Selisih antar model teratas kecil** (MLP 0,809, SVM 0,804, Logistic Regression 0,802 pada CV) dan berada dalam rentang noise untuk data sekecil ini. Pemilihan MLP adalah hasil aturan yang ditetapkan di awal, bukan klaim bahwa MLP jauh lebih baik. Random Forest jelas paling lemah, wajar karena fitur TF-IDF sparse dan data kecil.

## 7. Evaluasi model akhir (dilatih pada TRAIN saja, belum melihat TEST)

| Data | Akurasi | Macro-F1 | n |
|---|---|---|---|
| TEST (stratified 20%) | 0,837 | 0,848 | 92 |
| TEST_INDEPENDEN (parafrase baru) | 0,901 | 0,903 | 121 |
| UJI_FINAL (kalimat baru, dipakai sekali) | 0,917 | 0,917 | 60 |

**Overfitting.** Skor pada data latih 1,000 (akurasi dan macro-F1), sedangkan pada TEST 0,837 dan 0,848, selisih sekitar 0,15–0,16. Model menghafal data latih. Hal ini juga terjadi pada Logistic Regression (TRAIN 1,0, TEST 0,838, selisih 0,162), jadi penyebab utamanya adalah data latih kecil dengan jumlah fitur yang besar, bukan jenis algoritma. Skor cross-validation (0,809) dan TEST (0,84) berdekatan, sehingga kemampuan sebenarnya pada kalimat baru diperkirakan sekitar 0,8. Upaya yang dilakukan: regularisasi disetel lewat cross-validation, bobot keyword diperkecil, dan data ditambah (selisih TRAIN–TEST turun dari 0,229 menjadi 0,152; catatan: isi TEST ikut berubah sehingga angka ini indikatif).

**Sebelum dan sesudah penambahan 87 kalimat latih (MLP):**

| | Sebelum | Sesudah |
|---|---|---|
| Data TRAIN / TEST | 296 / 74 | 365 / 92 |
| CV macro-F1 (rata-rata 5 seed) | 0,804 | 0,809 |
| TEST macro-F1 | 0,771 | 0,842 (rata-rata 5 seed) |
| TEST_INDEP macro-F1 (**data sama, perbandingan adil**) | 0,875 | 0,908 |
| Kesalahan pada TEST_INDEP | 17 dari 121 | 12 dari 121 |
| Ambang confidence | 0,30 | 0,45 |

Hanya TEST_INDEPENDEN yang bisa dibandingkan langsung, karena TEST dan CV dihitung pada kumpulan kalimat yang berbeda.

**Analisis kesalahan** (TEST_INDEPENDEN, setelah penambahan data):
1. **Intent yang saling beririsan.** Jawaban resmi INT-004, INT-010, dan INT-020 sama-sama membahas H-1 dan pesanan dadakan, sehingga kalimat seperti "Harus pesan H-1 ya kak?" mudah tertukar. Di cross-validation, pemesanan (INT-005) sering tertukar dengan pembayaran (INT-006), dan status pesanan (INT-008) dengan lokasi/pengiriman (INT-007).
2. **Kata yang terlalu kuat menarik.** Kata "jam" atau "H-1" menarik prediksi ke INT-010, dan "pesanan saya" ke INT-008 (keyword DS yang terlalu umum ikut berperan).
3. **Pertanyaan di luar topik** (INT-016) masih kadang ditebak sebagai intent toko, misalnya pertanyaan matematika atau pengetahuan umum.
4. **Istilah yang belum cukup terwakili,** misalnya "registrasi".
5. Pada kasus tertentu pertanyaan sah salah dikenali sebagai di luar topik (contoh: "Ada rekomendasi paket hemat?"), yang merugikan pengguna karena bot akan menolak.

**F1 per intent (cross-validation pada TRAIN, model akhir).** Intent dengan F1 terendah adalah INT-005 (cara pemesanan, 0,556), INT-003 (jenis produk, 0,596), INT-013 (rekomendasi produk, 0,714), dan INT-007 (lokasi toko dan pengiriman, 0,737). Yang tertinggi INT-019 (0,974) dan INT-017 (0,966). Pasangan yang paling sering tertukar adalah INT-008 → INT-007 dan INT-005 → INT-006 (masing-masing 3 kali). INT-005 juga beberapa kali ditebak sebagai INT-016 (di luar topik), dan INT-003 tertukar dengan banyak intent lain, kemungkinan karena pertanyaan produk sangat beragam. Intent yang lemah ini menjadi prioritas bila data ditambah.

## 8. Ambang confidence dan fallback

Model selalu menebak salah satu intent, bahkan untuk pertanyaan yang tidak ada di FAQ. Karena itu setiap tebakan punya *confidence*: bila **di bawah ambang**, pertanyaan tidak dijawab otomatis dan dialihkan.

Ambang dipilih dari probabilitas *out-of-fold* di TRAIN (bukan dari TEST) dan 12 pertanyaan PROBE (pertanyaan toko yang tidak ada di FAQ). Aturan yang ditetapkan sebelum melihat hasil: **ambang terkecil** dengan akurasi jawaban ≥ 0,88 **dan** minimal 90% pertanyaan PROBE dialihkan.

| Ambang | Pertanyaan in-scope dijawab | Akurasi yang dijawab | PROBE dialihkan |
|---|---|---|---|
| 0,30 | 77% | 0,904 | 67% |
| 0,40 | 66% | 0,942 | 83% |
| **0,45** | **62%** | **0,942** | **92%** |
| 0,50 | 56% | 0,951 | 92% |

**Ambang terpilih: 0,45.** Ambang 0,40 belum memenuhi syarat PROBE (83%). Ambang 0,50 memenuhi syarat, tetapi lebih banyak pertanyaan dialihkan (hanya 56% dijawab dibanding 62%), sehingga 0,45 dipilih. Dampak pada data uji:

| Data | Dijawab bot | Akurasi yang dijawab | Dialihkan |
|---|---|---|---|
| TEST | 65% | 0,933 | 35% |
| TEST_INDEPENDEN | 73% | 0,977 | 27% |
| PROBE (di luar cakupan) | 8% | – | 92% |

Trade-off: ambang yang lebih ketat membuat jawaban bot lebih akurat, tetapi admin menerima lebih banyak pertanyaan. Ambang dapat diubah lewat variabel lingkungan `AMBANG_CONFIDENCE` tanpa mengubah kode.

**Kelemahan yang diketahui:**
- PROBE hanya 12 pertanyaan, jadi angka pengalihan bersifat indikatif.
- Ambang tidak menangkap kasus *salah-yakin*. Contoh: "Bisa kirim pesanan ke luar negeri?" ditebak INT-007 dengan confidence 0,86 dan lolos ambang.
- Ambang yang lebih rendah meloloskan lebih banyak kesalahan: pada ambang lama 0,30, sebagian besar dari 12 kesalahan TEST_INDEPENDEN masih punya confidence di atas ambang sehingga tetap dijawab salah. Pada ambang 0,45 hanya sedikit yang lolos (akurasi yang dijawab 0,977).


## 9. REST API (`main.py`)

Dibangun dengan FastAPI. Dokumentasi interaktif otomatis (Swagger) di `/docs`.

**Menjalankan:**
```
pip install -r requirements.txt
uvicorn main:app --reload
```
Server berjalan di `http://127.0.0.1:8000`. Model dimuat dari `model/intent_mlp_gen_ai.joblib` saat server menyala.

**`GET /health`** – cek server hidup.
```json
{"status": "ok", "ambang_confidence": 0.45}
```

**`POST /predict-intent`** – prediksi intent.

Request:
```json
{"text": "berapa ongkir ke jakarta"}
```
`text` wajib diisi, tidak boleh kosong atau hanya spasi, maksimal 500 karakter.

Response (200):
```json
{
  "intent": "INT-018",
  "confidence": 0.9537,
  "dialihkan_ke_admin": false,
  "di_luar_topik": false,
  "jawaban": "Halo Kak! Kami melayani pengiriman ke area Depok, ...",
  "escalate": true
}
```

| Field | Arti |
|---|---|
| `intent` | Intent yang diprediksi |
| `confidence` | Keyakinan model (0–1) |
| `dialihkan_ke_admin` | `true` bila confidence di bawah ambang; `jawaban` berisi teks `FALLBACK` |
| `di_luar_topik` | `true` bila intent INT-016 dan model yakin (bot sebaiknya menolak dengan sopan) |
| `jawaban` | Teks jawaban dari `model/faq_answers.json` (jawaban jam buka/tutup INT-001 mengikuti waktu WIB) |
| `escalate` | Penanda dari data DS bahwa topik ini sebaiknya diarahkan ke admin |

Respons error:
- `422` – input tidak valid: `{"error": "input_tidak_valid", "pesan": "..."}`
- `500` – model gagal memproses: `{"detail": "Model gagal memproses pesan."}`

Keputusan akhir cara menampilkan jawaban (menolak, mengalihkan, atau melengkapi dengan fitur generatif) ada pada sistem chatbot yang memanggil API ini.

## 10. Struktur proyek

```
data/            dataset, augment.py, keywords.json, intent_dataset.csv
model/           intent_mlp_gen_ai.joblib, faq_answers.json
model_intent/    preprocessing.py, feature_extraction.py, pipeline_training.py, predict.py
build_data.py    membangun intent_dataset.csv, keywords.json, faq_answers.json
perbandingan.py  tuning dan pemilihan algoritma
01_model_intent.ipynb   seluruh eksperimen dan evaluasi
main.py          REST API model intent
jalankan_api.bat pintasan Windows untuk menjalankan API (klik dua kali)
requirements.txt
```

Urutan melatih ulang model (hanya untuk pembuat model): `python build_data.py` → jalankan `01_model_intent.ipynb` → `uvicorn main:app --reload`.


## 11. Keterbatasan

1. Data kecil (12–24 kalimat latih per intent) dan sebagian besar disusun tim (DS dan Gen AI); tidak ada log chat pelanggan asli. Skor sekitar 0,8–0,9 adalah perkiraan awal.
2. TEST_INDEPENDEN dan PROBE disusun sendiri, dan kalimat tambahan ditulis setelah melihat jenis kesalahan, sehingga skornya agak optimis.
3. Overfitting sedang (TRAIN 1,0 vs TEST sekitar 0,85). Setelah data ditambah, selisih TRAIN–TEST turun dari 0,229 menjadi 0,152, tetapi angka ini hanya gambaran karena isi TEST ikut berubah. Pada TEST_INDEPENDEN yang isinya tetap sama, macro-F1 naik dari 0,875 menjadi 0,908.
4. Selisih antar algoritma teratas berada dalam rentang noise.
5. Klasifikasi tertutup: hanya 20 intent, dan kalimat dengan dua maksud hanya mendapat satu label.
6. Ambang tidak menangkap kasus salah-yakin; PROBE hanya 12 kalimat.
7. Batas antar-intent tertentu (INT-004, INT-010, INT-020) memang beririsan pada jawaban resminya.
8. Jawaban jam buka mengikuti hari dan jam saja, tanggal merah belum diperhitungkan.
9. Jawaban status pesanan (INT-008) di data berupa template, belum terhubung ke database pesanan.
10. UJI_FINAL hanya 60 kalimat (3 per intent) dan disusun dengan bantuan AI, jadi satu kalimat salah saja mengubah skor sekitar 1,7 poin. Angkanya sebaiknya dibaca sebagai indikasi, bukan angka pasti.
