# Panduan Integrasi Full-stack — Chatbot by.ficlo

**Versi:** 1.0  
**Backend:** FastAPI  
**Format komunikasi:** HTTP + JSON  
**Dokumen pendamping:** `API_CONTRACT.md`

Dokumen ini ditujukan untuk tim Full-stack yang menghubungkan frontend website by.ficlo ke backend AI. Integrasi di bawah menggunakan JavaScript `fetch` standar agar dapat diadaptasi ke React, Vue, Next.js, Nuxt, atau frontend JavaScript lainnya.

---

## 1. Endpoint yang digunakan frontend

| Kebutuhan frontend | Method | Endpoint | Request field | Response utama |
|---|---|---|---|---|
| Memeriksa API | GET | `/health` | Tidak ada | `status` |
| Mengirim pesan chatbot | POST | `/chat` | `pesan` | `jawaban` |
| Menganalisis ulasan | POST | `/v1/sentiment` | `ulasan` | `sentimen`, `confidence`, `probabilitas` |
| Menguji klasifikasi intent secara langsung | POST | `/predict-intent` | `text` | `intent`, `confidence`, `jawaban`, dan flag routing |

Untuk tampilan chatbot pelanggan, gunakan `/chat`. Frontend umumnya tidak perlu memanggil `/predict-intent` secara terpisah karena proses intent sudah dilakukan di dalam alur backend `/chat`.

Gunakan `/v1/sentiment` hanya pada fitur yang memang membutuhkan analisis ulasan, misalnya halaman review atau dashboard admin. Endpoint sentimen tidak otomatis dipanggil oleh `/chat`.

---

## 2. Base URL

### Pengembangan lokal pada komputer yang sama

```text
http://127.0.0.1:8000
```

Jalankan backend dari folder project:

```powershell
python -m uvicorn main:app --host 127.0.0.1 --port 8000
```

Biarkan terminal backend tetap aktif. Swagger dapat dibuka di:

```text
http://127.0.0.1:8000/docs
```

### Frontend dan backend pada komputer berbeda

`127.0.0.1` dari browser menunjuk ke komputer pengguna/browser itu sendiri, bukan otomatis ke komputer yang menjalankan backend.

Untuk pengujian satu jaringan lokal:

1. Jalankan backend agar menerima koneksi jaringan, misalnya:

   ```powershell
   python -m uvicorn main:app --host 0.0.0.0 --port 8000
   ```

2. Dapatkan alamat IP lokal komputer backend.
3. Gunakan `http://<IP-KOMPUTER-BACKEND>:8000` sebagai base URL dari frontend.
4. Pastikan firewall mengizinkan koneksi ke port yang digunakan dan origin frontend diizinkan oleh CORS.

Untuk deployment, tim backend harus memberikan base URL server yang dapat dijangkau frontend, misalnya `https://api.domain-resmi.example`. Alamat tersebut hanya contoh format, bukan alamat deployment yang sudah tersedia.

---

## 3. Konfigurasi base URL di frontend

Simpan base URL di konfigurasi environment frontend, bukan di dalam banyak file komponen.

Contoh nama konfigurasi yang bisa disepakati:

```text
API_BASE_URL=http://127.0.0.1:8000
```

Cara membaca environment variable berbeda menurut framework/bundler. Contoh berikut adalah helper JavaScript umum; tim frontend dapat mengisi `API_BASE_URL` sesuai mekanisme project mereka.

Jangan menaruh `GEMINI_API_KEY` atau secret backend apa pun di frontend. Browser hanya perlu mengetahui base URL API.

---

## 4. Buat helper API di frontend

Contoh file yang dapat dibuat oleh tim frontend: `src/services/byficloApi.js`.

```javascript
// Ganti nilai ini dengan base URL dari konfigurasi environment frontend.
const API_BASE_URL = "http://127.0.0.1:8000";

async function requestJson(path, body) {
  const response = await fetch(`${API_BASE_URL}${path}`, {
    method: "POST",
    headers: {
      "Content-Type": "application/json",
      "Accept": "application/json"
    },
    body: JSON.stringify(body)
  });

  const data = await response.json().catch(() => ({}));

  if (!response.ok) {
    const message = data.pesan || data.detail || `HTTP ${response.status}`;
    const error = new Error(message);
    error.status = response.status;
    error.response = data;
    throw error;
  }

  return data;
}

// Untuk chat pelanggan: POST /chat
export async function kirimPesanChat(pesan) {
  const cleanMessage = String(pesan ?? "").trim();

  if (!cleanMessage) {
    throw new Error("Pesan tidak boleh kosong.");
  }

  if (cleanMessage.length > 500) {
    throw new Error("Pesan maksimal 500 karakter.");
  }

  const data = await requestJson("/chat", {
    pesan: cleanMessage
  });

  return data.jawaban;
}

// Untuk analisis ulasan: POST /v1/sentiment
export async function analisisSentimen(ulasan) {
  const cleanReview = String(ulasan ?? "").trim();

  if (!cleanReview) {
    throw new Error("Ulasan tidak boleh kosong.");
  }

  if (cleanReview.length > 2000) {
    throw new Error("Ulasan maksimal 2.000 karakter.");
  }

  return requestJson("/v1/sentiment", {
    ulasan: cleanReview
  });
}

// Opsional: cek apakah backend merespons.
export async function cekStatusAPI() {
  const response = await fetch(`${API_BASE_URL}/health`);
  const data = await response.json().catch(() => ({}));

  if (!response.ok) {
    throw new Error(data.detail || `HTTP ${response.status}`);
  }

  return data;
}
```

---

## 5. Cara memakai helper dari komponen frontend

### Mengirim pesan chatbot

Panggil fungsi `kirimPesanChat(pesan)` saat pengguna menekan tombol kirim atau menekan Enter pada kolom chat.

Contoh pola penggunaan umum:

```javascript
import { kirimPesanChat } from "./services/byficloApi";

async function handleSendMessage(pesan) {
  try {
    // Tampilkan indikator loading di UI sebelum request.
    const jawaban = await kirimPesanChat(pesan);

    // Tampilkan jawaban di area percakapan.
    console.log("Jawaban chatbot:", jawaban);
    return jawaban;
  } catch (error) {
    console.error("Chat API error:", error);
    // Tampilkan pesan error yang ramah dan opsi coba lagi.
    throw error;
  }
}
```

Urutan UI yang disarankan:

1. Pengguna mengetik pesan.
2. Frontend memvalidasi pesan tidak kosong dan maksimal 500 karakter.
3. Frontend menambahkan pesan pengguna ke tampilan chat.
4. Frontend menampilkan indikator loading.
5. Frontend memanggil `POST /chat`.
6. Jika berhasil, frontend menampilkan field `jawaban`.
7. Jika gagal, frontend menampilkan pesan error yang ramah dan menyediakan opsi coba lagi.

### Menganalisis ulasan

Contoh pola penggunaan:

```javascript
import { analisisSentimen } from "./services/byficloApi";

async function handleAnalyzeReview(ulasan) {
  try {
    const hasil = await analisisSentimen(ulasan);

    console.log("Sentimen:", hasil.sentimen);
    console.log("Confidence:", hasil.confidence);
    console.log("Probabilitas:", hasil.probabilitas);

    return hasil;
  } catch (error) {
    console.error("Sentiment API error:", error);
    throw error;
  }
}
```

Contoh response yang perlu diantisipasi frontend:

```json
{
  "sentimen": "netral",
  "confidence": 0.6294,
  "probabilitas": {
    "negatif": 0.1783,
    "netral": 0.6294,
    "positif": 0.1923
  }
}
```

Angka tersebut merupakan contoh format response. Frontend sebaiknya menampilkan label dan confidence sebagai hasil prediksi model, bukan sebagai penilaian mutlak. Model saat ini dilatih menggunakan dataset dummy.

---

## 6. Penanganan status dan error

| HTTP status | Makna | Tindakan frontend |
|---|---|---|
| `200` | Request berhasil | Tampilkan hasil dari response. |
| `422` | Input tidak sesuai validasi | Tampilkan pesan validasi dan minta pengguna memperbaiki input. |
| `500` | Terjadi kegagalan server | Tampilkan pesan umum dan sediakan opsi coba lagi. |
| `503` | Model sentimen belum tersedia, jika dikembalikan backend | Tampilkan bahwa fitur analisis sentimen sedang tidak tersedia. |
| Network error / CORS error | Browser tidak berhasil menjangkau API atau origin tidak diizinkan | Periksa base URL, status backend, jaringan, dan konfigurasi CORS. |

Batas input yang perlu diikuti:

- `/chat`: field `pesan`, string 1–500 karakter.
- `/predict-intent`: field `text`, string 1–500 karakter.
- `/v1/sentiment`: field `ulasan`, string 1–2.000 karakter.

---

## 7. Batasan integrasi saat ini

1. **Chat belum memiliki memori percakapan di backend.** Setiap request `/chat` diproses mandiri. Frontend boleh menampilkan riwayat pesan lokal di UI, tetapi backend belum menerima `conversation_id` atau riwayat chat sebelumnya sebagai konteks.
2. **Sentiment analysis adalah endpoint terpisah.** `/chat` tidak menjalankan analisis sentimen otomatis.
3. **Model sentimen masih prototype.** Dataset training yang digunakan adalah dataset dummy; hasil perlu divalidasi dengan data ulasan asli berlabel sebelum dijadikan dasar keputusan bisnis.
4. **Belum ada autentikasi API dalam kontrak saat ini.** Jangan mengekspos API publik sebelum autentikasi, rate limiting, HTTPS, dan perlindungan abuse disiapkan.
5. **CORS saat ini untuk pengembangan.** Backend menggunakan `allow_origins=["*"]`; sebelum produksi, backend perlu membatasi origin ke domain frontend resmi.
6. **API key Gemini hanya berada di backend.** Jangan mengirim atau menyimpan API key Gemini dalam kode frontend, browser, atau repository publik.

---

## 8. Checklist serah-terima Full-stack

### Backend

- [ ] Backend memberikan base URL untuk development.
- [ ] `GET /health` merespons `200 OK`.
- [ ] `POST /chat` menerima field `pesan` dan mengembalikan `jawaban`.
- [ ] `POST /v1/sentiment` menerima field `ulasan` dan mengembalikan `sentimen`, `confidence`, serta `probabilitas`.
- [ ] CORS mengizinkan origin frontend development.
- [ ] Backend memberi tahu tim frontend setiap perubahan endpoint atau field.

### Frontend

- [ ] Base URL disimpan pada konfigurasi environment frontend.
- [ ] Komponen chat menggunakan helper `kirimPesanChat()`.
- [ ] UI menampilkan loading saat menunggu jawaban chatbot.
- [ ] UI menampilkan jawaban dari response `jawaban`.
- [ ] UI menangani error 422, 500, dan network error.
- [ ] Fitur ulasan menggunakan `analisisSentimen()` bila memang dibutuhkan.
- [ ] UI menampilkan sentimen dan confidence sebagai prediksi model.
- [ ] Tidak ada API key Gemini di frontend.

### Sebelum produksi

- [ ] Backend sudah memiliki URL deployment HTTPS.
- [ ] CORS dibatasi ke domain resmi frontend.
- [ ] Autentikasi dan rate limiting disiapkan.
- [ ] Dataset dan performa model sentimen divalidasi menggunakan data ulasan asli.
- [ ] Kontrak API diperbarui jika implementasi berubah.

---

**Catatan:** Panduan ini menggunakan endpoint dan nama field pada kontrak API by.ficlo. Tim Full-stack perlu mencocokkan konfigurasi base URL, framework, dan lokasi file helper dengan struktur frontend yang sebenarnya.
