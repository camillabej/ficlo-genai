# API Contract — Chatbot by.ficlo

**Versi:** 1.3  
**Framework:** FastAPI  
**Format komunikasi:** HTTP dengan JSON  
**Status:** Kontrak untuk integrasi dan pengujian lokal/deployment

Dokumen ini menjelaskan endpoint yang disediakan oleh `main.py` untuk integrasi website/frontend by.ficlo dengan layanan Model Intent dan chatbot RAG.

---

## 1. Base URL

Untuk deployment (online, yang digunakan pada website):
```text
https://ficlo-chatbot-api-production.up.railway.app
```

Swagger UI online:
```text
https://ficlo-chatbot-api-production.up.railway.app/docs
```

Untuk pengujian di komputer lokal:

```text
http://127.0.0.1:8000
```

Swagger UI tersedia di:

```text
http://127.0.0.1:8000/docs
```

Base URL produksi akan mengikuti alamat host tempat API di-deploy. Jangan menggunakan alamat `127.0.0.1` dari browser pengguna untuk mengakses server produksi.

## 2. Ringkasan endpoint

| Method | Endpoint | Fungsi |
|---|---|---|
| `GET` | `/health` | Memeriksa status layanan API dan melihat threshold confidence intent. |
| `POST` | `/predict-intent` | Mengklasifikasikan pesan menjadi intent dan mengembalikan informasi routing/FAQ. |
| `POST` | `/chat` | Memproses pesan melalui alur chatbot: Model Intent, routing, RAG/ChromaDB, dan Gemini sesuai hasil routing; menerima `session_id` opsional untuk memisahkan state rekomendasi per pengunjung. |
| `POST` | `/v1/sentiment` | Menganalisis sentimen sebuah ulasan menggunakan model klasifikasi sentimen. |

Semua request dengan body harus menggunakan header:

```http
Content-Type: application/json
```

---

## 3. GET `/health`

Memeriksa apakah aplikasi FastAPI aktif.

### Request

```http
GET /health
```

Tidak membutuhkan request body.

### Response sukses — `200 OK`

```json
{
  "status": "ok",
  "ambang_confidence": 0.45,
  "service": "by.ficlo Chatbot API"
}
```

`ambang_confidence` merupakan threshold yang digunakan oleh Model Intent. Nilai aktual mengikuti konfigurasi `AMBANG_CONFIDENCE` pada environment; jika tidak diatur, kode Model Intent menggunakan nilai default `0.45`.

Catatan: endpoint ini memeriksa bahwa aplikasi merespons. Endpoint ini bukan pengujian menyeluruh terhadap ketersediaan Gemini API atau kualitas retrieval ChromaDB.

---

## 4. POST `/predict-intent`

Mengirimkan satu pesan ke Model Intent untuk memperoleh hasil klasifikasi intent.

### Request

```http
POST /predict-intent
```

### Request body

| Field | Tipe | Wajib | Aturan |
|---|---|---|---|
| `text` | string | Ya | Setelah spasi di awal/akhir dihapus, tidak boleh kosong; maksimum 500 karakter. |

Contoh:

```json
{
  "text": "Apa saja jenis produk yang dijual oleh by.ficlo?"
}
```

### Response sukses — `200 OK`

```json
{
  "intent": "INT-003",
  "confidence": 0.5268,
  "dialihkan_ke_admin": false,
  "di_luar_topik": false,
  "jawaban": "Jawaban FAQ berdasarkan hasil klasifikasi.",
  "escalate": false
}
```

Nilai pada contoh di atas hanya ilustrasi format response. Nilai aktual bergantung pada pesan dan hasil prediksi model.

### Arti field response

| Field | Tipe | Keterangan |
|---|---|---|
| `intent` | string | Label intent hasil prediksi model, misalnya `INT-003`. |
| `confidence` | number | Confidence prediksi model, dibulatkan hingga empat angka desimal. |
| `dialihkan_ke_admin` | boolean | `true` jika confidence prediksi berada di bawah threshold Model Intent. |
| `di_luar_topik` | boolean | `true` jika label hasil prediksi adalah `INT-016` dan prediksi tidak dialihkan karena confidence rendah. |
| `jawaban` | string | Jawaban FAQ atau fallback yang dipilih API berdasarkan intent dan status pengalihan. |
| `escalate` | boolean | Penanda bahwa jawaban/intent tersebut memerlukan penanganan admin sesuai konfigurasi FAQ. |

### Contoh cURL

```bash
curl -X POST "http://127.0.0.1:8000/predict-intent" \
  -H "Content-Type: application/json" \
  -d "{\"text\":\"Apa saja jenis produk yang dijual oleh by.ficlo?\"}"
```

---

## 5. POST `/chat`

Endpoint utama yang digunakan frontend untuk mengirim pesan pelanggan dan menerima jawaban chatbot by.ficlo.

Endpoint ini memanggil fungsi `jawab()` dari `chatbot_florist.py`. Fungsi tersebut menggunakan hasil Model Intent untuk menentukan alur selanjutnya. Pertanyaan yang diarahkan ke RAG akan dicari konteksnya melalui ChromaDB, kemudian konteks yang relevan dikirim ke Gemini untuk menyusun jawaban.

### Request

```http
POST /chat
```

### Request body

| Field | Tipe | Wajib | Aturan |
|---|---|---|---|
| `pesan` | string | Ya | Setelah spasi di awal/akhir dihapus, tidak boleh kosong; maksimum 500 karakter. |
| `session_id` | string | Tidak | ID sesi unik dan stabil untuk satu pengunjung. Digunakan untuk memisahkan state/alur Tanya Rekomendasi antar pelanggan. Jika tidak dikirim, backend menggunakan satu sesi bersama sebagai kompatibilitas dengan pemanggilan lama. |

Contoh request dengan `session_id`:

```json
{
  "pesan": "Apa saja jenis produk yang tersedia di by.ficlo?",
  "session_id": "visitor-550e8400-e29b-41d4-a716-446655440000"
}
```

Contoh request tanpa `session_id` (tetap didukung untuk kompatibilitas):

```json
{
  "pesan": "Apa saja jenis produk yang tersedia di by.ficlo?"
}
```

### Penggunaan `session_id`

- Frontend sebaiknya membuat satu ID unik per pengunjung, misalnya menggunakan `crypto.randomUUID()`, lalu menyimpannya di `localStorage` agar ID yang sama digunakan pada request berikutnya.
- Untuk pelanggan yang login, frontend dapat menggunakan ID sesi yang terkait dengan akun pelanggan. Hindari mengirim data pribadi langsung sebagai `session_id`.
- `session_id` memisahkan state/alur Tanya Rekomendasi antar pelanggan. Contohnya, jawaban budget `200 rb` dari satu pelanggan tidak tercampur dengan alur rekomendasi pelanggan lain.
- State sesi disimpan di memori server dan sesi yang tidak digunakan selama 30 menit otomatis dihapus.
- Jika `session_id` tidak dikirim, semua permintaan tanpa ID akan memakai satu sesi bersama. Karena itu, frontend sebaiknya selalu mengirim `session_id`.
- `session_id` bukan fitur penyimpanan seluruh riwayat chat. Kontrak ini tidak menyediakan `conversation_id` atau konteks percakapan umum lintas request.

### Response sukses — `200 OK`

```json
{
  "jawaban": "Halo Kak! by.ficlo menyediakan berbagai pilihan produk bunga ..."
}
```

Isi `jawaban` merupakan teks yang dihasilkan oleh alur chatbot. Bentuk jawaban dapat berupa respons FAQ, respons eskalasi admin, fallback, atau jawaban Gemini berdasarkan konteks RAG, sesuai hasil routing.

### Contoh cURL

```bash
curl -X POST "http://127.0.0.1:8000/chat" \
  -H "Content-Type: application/json" \
  -d "{\"pesan\":\"Apa saja jenis produk yang tersedia di by.ficlo?\",\"session_id\":\"visitor-550e8400-e29b-41d4-a716-446655440000\"}"
```

### Alur pemrosesan

1. Frontend mengirimkan `pesan` ke endpoint `/chat`.
2. `main.py` memanggil `jawab(pesan)` dari `chatbot_florist.py`.
3. Chatbot meminta prediksi Model Intent melalui endpoint `/predict-intent`.
4. Chatbot memilih jawaban FAQ, eskalasi admin, penolakan di luar konteks, atau RAG sesuai hasil prediksi dan aturan routing.
5. Pada jalur RAG, pertanyaan diubah menjadi embedding, ChromaDB mencari konteks, dan hasil retrieval yang lolos threshold diberikan kepada Gemini.
6. Jawaban dikembalikan ke frontend dalam field `jawaban`.

**Catatan sesi:** `session_id` digunakan untuk memisahkan dan melanjutkan state/alur Tanya Rekomendasi antar-request. State sesi disimpan di memori server, dihapus setelah 30 menit tidak aktif, dan hilang jika proses/server dimulai ulang. Implementasi ini belum menyediakan penyimpanan riwayat chat lengkap atau `conversation_id` untuk mempertahankan konteks percakapan umum. Jika backend dijalankan dengan beberapa worker/instance, state sesi perlu dipindahkan ke penyimpanan bersama agar konsisten.

---

## 6. POST `/v1/sentiment`

Endpoint untuk menganalisis sentimen dari teks ulasan pelanggan by.ficlo. Endpoint ini merupakan layanan terpisah dari `/chat`: pemanggilan `/v1/sentiment` tidak menjalankan percakapan chatbot dan tidak mengubah hasil jawaban chatbot.

### Request

```http
POST /v1/sentiment
```

### Request body

| Field | Tipe | Wajib | Aturan |
|---|---|---|---|
| `ulasan` | string | Ya | Setelah spasi di awal/akhir dihapus, tidak boleh kosong; maksimum 2.000 karakter. |

Contoh:

```json
{
  "ulasan": "Buketnya cantik banget, bunganya segar dan pengirimannya cepat!"
}
```

### Response sukses — `200 OK`

```json
{
  "sentimen": "positif",
  "confidence": 0.95,
  "probabilitas": {
    "negatif": 0.01,
    "netral": 0.04,
    "positif": 0.95
  }
}
```

Nilai di atas hanya contoh format response. Nilai aktual bergantung pada teks ulasan dan hasil prediksi model.

### Arti field response

| Field | Tipe | Keterangan |
|---|---|---|
| `sentimen` | string | Kelas sentimen hasil prediksi. Label yang digunakan: `positif`, `netral`, atau `negatif`. |
| `confidence` | number | Probabilitas kelas yang dipilih sebagai hasil prediksi, dalam rentang 0–1. |
| `probabilitas` | object | Probabilitas masing-masing kelas `negatif`, `netral`, dan `positif`. Nilai tiap kelas berada dalam rentang 0–1. |

### Contoh cURL

```bash
curl -X POST "http://127.0.0.1:8000/v1/sentiment" \
  -H "Content-Type: application/json" \
  -d "{\"ulasan\":\"Buketnya cantik banget dan pengirimannya cepat!\"}"
```

### Contoh penggunaan

Endpoint ini dapat digunakan oleh frontend pada halaman ulasan, dashboard admin, atau fitur analisis review. Frontend mengirimkan teks ulasan dan menampilkan nilai `sentimen` serta `confidence` yang diterima.

**Catatan:** Model sentimen saat ini merupakan prototype yang dilatih menggunakan dataset dummy. Hasil prediksi perlu diperlakukan sebagai estimasi model, bukan penilaian pasti terhadap pengalaman pelanggan. Evaluasi lebih lanjut dengan ulasan asli yang telah diberi label diperlukan sebelum penggunaan produksi.

---

## 7. Format error dan validasi

### HTTP `422 Unprocessable Entity`

Dikembalikan apabila request tidak memenuhi validasi, misalnya:

- Field wajib tidak dikirim.
- Field menggunakan nama yang salah.
- Nilai berupa string kosong atau hanya spasi.
- Panjang `text` pada `/predict-intent` atau `pesan` pada `/chat` melebihi 500 karakter.
- Panjang `ulasan` pada `/v1/sentiment` melebihi 2.000 karakter.
- Body bukan JSON yang sesuai dengan model request.
- `session_id`, jika dikirim ke `/chat`, harus berupa string sesuai skema endpoint.

Format response validasi yang ditangani aplikasi:

```json
{
  "error": "input_tidak_valid",
  "pesan": "Periksa format JSON. Gunakan field 'text' untuk /predict-intent, 'pesan' untuk /chat, atau 'ulasan' untuk /v1/sentiment. Teks tidak boleh kosong dan harus memenuhi batas panjang endpoint."
}
```

Nama field berbeda untuk setiap endpoint:

- `/predict-intent` menggunakan `text`.
- `/chat` menggunakan `pesan` dan dapat menerima `session_id` opsional.
- `/v1/sentiment` menggunakan `ulasan` (maksimum 2.000 karakter).

### HTTP `500 Internal Server Error`

Jika terjadi exception yang tidak dapat ditangani pada proses endpoint, aplikasi mengembalikan error berikut.

Untuk `/predict-intent`:

```json
{
  "detail": "Model gagal memproses pesan."
}
```

Untuk `/chat`:

```json
{
  "detail": "Chatbot gagal memproses pesan."
}
```

Untuk `/v1/sentiment`, kegagalan tak terduga:

```json
{
  "detail": "Model sentimen gagal memproses ulasan."
}
```

Jika file model sentimen tidak tersedia dan fungsi prediksi mengembalikan `FileNotFoundError`, endpoint dirancang mengembalikan `503 Service Unavailable`:

```json
{
  "detail": "Model sentimen belum tersedia."
}
```

Pada jalur chatbot, beberapa kegagalan internal RAG/Gemini dapat ditangani oleh `chatbot_florist.py` dengan mengembalikan pesan fallback. Dalam kondisi tersebut, endpoint dapat tetap memberikan `200 OK` karena fungsi chatbot menghasilkan teks jawaban fallback.

### Ringkasan status HTTP

| Status | Makna |
|---|---|
| `200` | Request berhasil diproses dan response dikembalikan. |
| `422` | Request tidak memenuhi validasi input. |
| `500` | Terjadi kegagalan server yang tidak berhasil dipulihkan oleh handler endpoint. |
| `503` | Model sentimen belum tersedia atau layanan sentimen belum siap, jika kondisi tersebut ditangani oleh endpoint. |

---

## 8. Panduan integrasi frontend

1. Kirim request ke endpoint `/chat` menggunakan method `POST`.
2. Gunakan header `Content-Type: application/json`.
3. Kirim pesan dengan nama field `pesan` dan sertakan `session_id` unik yang stabil untuk pengunjung.
4. Tampilkan nilai `jawaban` dari response kepada pengguna.
5. Tangani status `422` dengan meminta pengguna memperbaiki input.
6. Tangani status `500` dengan menampilkan pesan kesalahan umum dan menyediakan opsi untuk mencoba kembali.
7. Untuk analisis ulasan, kirim `POST /v1/sentiment` dengan field `ulasan`; tampilkan field `sentimen` dan `confidence`.

Contoh JavaScript menggunakan `fetch` untuk chatbot:

```javascript
// Buat satu ID stabil per pengunjung dan gunakan kembali untuk request /chat.
// crypto.randomUUID() tersedia pada secure context (HTTPS) dan localhost.
const SESSION_STORAGE_KEY = "byficlo_session_id";

function getSessionId() {
  let sessionId = localStorage.getItem(SESSION_STORAGE_KEY);

  if (!sessionId) {
    sessionId = crypto.randomUUID();
    localStorage.setItem(SESSION_STORAGE_KEY, sessionId);
  }

  return sessionId;
}

async function kirimPesan(pesan) {
  const response = await fetch("http://127.0.0.1:8000/chat", {
    method: "POST",
    headers: {
      "Content-Type": "application/json"
    },
    body: JSON.stringify({
      pesan,
      session_id: getSessionId()
    })
  });

  const data = await response.json();

  if (!response.ok) {
    throw new Error(data.pesan || data.detail || "Permintaan gagal.");
  }

  return data.jawaban;
}
```

Contoh JavaScript menggunakan `fetch` untuk analisis sentimen:

```javascript
async function analisisSentimen(ulasan) {
  const response = await fetch("http://127.0.0.1:8000/v1/sentiment", {
    method: "POST",
    headers: {
      "Content-Type": "application/json"
    },
    body: JSON.stringify({ ulasan })
  });

  const data = await response.json();

  if (!response.ok) {
    throw new Error(data.pesan || data.detail || "Analisis sentimen gagal.");
  }

  return data;
}
```

Contoh di atas menggunakan alamat lokal. Untuk website online ganti http://127.0.0.1:8000 dengan https://ficlo-chatbot-api-production.up.railway.app.

---

## 9. Konfigurasi dan catatan integrasi

### Environment variable

Aplikasi membutuhkan konfigurasi yang digunakan oleh modul chatbot dan Model Intent.

| Variable | Keterangan |
|---|---|
| `GEMINI_API_KEY` | API key untuk mengakses Gemini. Simpan di environment server, jangan pernah ditanam di frontend atau dikirim ke browser. |
| `GEMINI_MODEL` | Nama model generatif. Jika tidak diatur, `chatbot_florist.py` menggunakan default `gemini-3.5-flash-lite`. |
| `INTENT_API_URL` | URL endpoint `/predict-intent` yang dipanggil oleh `chatbot_florist.py`. Default lokal: `http://127.0.0.1:8000/predict-intent`. |
| `AMBANG_CONFIDENCE` | Threshold confidence Model Intent. Default pada kode prediksi adalah `0.45`. |

Pastikan `INTENT_API_URL` mengarah ke endpoint Model Intent yang benar pada lingkungan tempat chatbot berjalan. Untuk deployment dengan port dinamis, jangan mengandalkan nilai default lokal tanpa menyesuaikannya.

### CORS

Konfigurasi saat ini mengizinkan semua origin (`allow_origins=["*"]`) untuk memudahkan pengujian integrasi. Sebelum deployment produksi, batasi daftar origin ke domain frontend resmi.

### Autentikasi dan keamanan

Kontrak saat ini belum menetapkan autentikasi atau API key untuk pemanggil endpoint. Jangan mengekspos API ke internet sebagai layanan produksi sebelum mekanisme autentikasi, pembatasan akses, HTTPS, dan pengelolaan secret disiapkan.

### State sesi dan riwayat percakapan

Endpoint `/chat` menerima satu pesan per request dan mengembalikan satu jawaban. `session_id` digunakan secara terbatas untuk memisahkan serta melanjutkan state/alur Tanya Rekomendasi antar-request; field ini bukan ID riwayat percakapan lengkap. Backend belum menyediakan `conversation_id` atau penyimpanan seluruh riwayat chat untuk mempertahankan konteks percakapan umum. Jika fitur multi-turn conversation history dibutuhkan, kontrak dan implementasi backend perlu diperluas terlebih dahulu.

---

## 10. Checklist integrasi

- [ ] Frontend menggunakan base URL API yang benar.
- [ ] Frontend mengirim `POST /chat` dengan field `pesan`.
- [ ] Frontend membuat dan mengirim `session_id` unik yang stabil untuk setiap pengunjung.
- [ ] Frontend membaca field `jawaban` dari response `/chat`.
- [ ] Frontend mengirim `POST /v1/sentiment` dengan field `ulasan` saat membutuhkan analisis sentimen.
- [ ] Frontend membaca `sentimen`, `confidence`, dan `probabilitas` dari response sentimen.
- [ ] Frontend menangani response `422`, `500`, dan `503` sesuai endpoint.
- [ ] Tim memastikan `/health` dapat diakses.
- [ ] Tim memastikan `INTENT_API_URL` benar pada environment deployment.
- [ ] CORS dibatasi ke domain resmi sebelum produksi.
- [ ] Autentikasi dan perlindungan API disiapkan sebelum API dibuka ke publik.

