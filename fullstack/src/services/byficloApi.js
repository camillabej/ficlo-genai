// Helper frontend untuk mengakses REST API by.ficlo.
// Sesuaikan BASE_URL dengan alamat backend development/deployment.

const BASE_URL = "http://127.0.0.1:8000";

async function parseResponse(response) {
  const data = await response.json().catch(() => ({}));

  if (!response.ok) {
    const message =
      data.pesan || data.detail || `Permintaan gagal (HTTP ${response.status}).`;
    const error = new Error(message);
    error.status = response.status;
    error.data = data;
    throw error;
  }

  return data;
}

async function postJson(path, payload) {
  const response = await fetch(`${BASE_URL}${path}`, {
    method: "POST",
    headers: {
      "Content-Type": "application/json",
      Accept: "application/json",
    },
    body: JSON.stringify(payload),
  });

  return parseResponse(response);
}

/** Kirim pesan ke chatbot. Batas backend: 1-500 karakter. */
export async function kirimPesanChat(pesan) {
  const value = String(pesan ?? "").trim();
  if (!value) throw new Error("Pesan tidak boleh kosong.");
  if (value.length > 500) throw new Error("Pesan maksimal 500 karakter.");

  const data = await postJson("/chat", { pesan: value });
  return data.jawaban;
}

/** Analisis sentimen ulasan. Batas backend: 1-2.000 karakter. */
export async function analisisSentimen(ulasan) {
  const value = String(ulasan ?? "").trim();
  if (!value) throw new Error("Ulasan tidak boleh kosong.");
  if (value.length > 2000) throw new Error("Ulasan maksimal 2.000 karakter.");

  return postJson("/v1/sentiment", { ulasan: value });
}

/** Cek apakah API backend dapat dijangkau. */
export async function cekStatusAPI() {
  const response = await fetch(`${BASE_URL}/health`, {
    method: "GET",
    headers: { Accept: "application/json" },
  });

  return parseResponse(response);
}

/**
 * Opsional: endpoint debug Model Intent.
 * Untuk UI chatbot pelanggan, gunakan kirimPesanChat() agar routing tetap di backend.
 */
export async function prediksiIntent(text) {
  const value = String(text ?? "").trim();
  if (!value) throw new Error("Teks tidak boleh kosong.");
  if (value.length > 500) throw new Error("Teks maksimal 500 karakter.");

  return postJson("/predict-intent", { text: value });
}
