"""
Uji kegagalan AI: memastikan chatbot tetap memberi jawaban yang aman saat
Gemini tidak tersedia, timeout, kuota habis, jawaban kosong, indeks RAG hilang,
atau API model intent mati.

Gemini, retrieval, dan model intent DISIMULASIKAN (tidak memanggil layanan asli),
sehingga uji ini tidak memakai kuota Gemini dan tidak perlu server menyala.

Cara pakai (dari folder utama, environment aktif):
    python uji_kegagalan.py

Hasil: tabel di terminal dan data/hasil_uji_kegagalan.csv
"""

import csv
import io
import time
from contextlib import redirect_stdout
from pathlib import Path

import chatbot_florist as cb

ROOT = Path(__file__).resolve().parent
FILE_HASIL = ROOT / "data" / "hasil_uji_kegagalan.csv"

# ------------------------------------------------------------
# Simulasi kegagalan
# ------------------------------------------------------------
try:
    from google.genai import errors as genai_errors

    def error_kuota():
        return genai_errors.ClientError(
            429, {"error": {"code": 429, "message": "Resource has been exhausted (e.g. check quota).",
                            "status": "RESOURCE_EXHAUSTED"}}
        )

    def error_server():
        return genai_errors.ServerError(
            503, {"error": {"code": 503, "message": "The model is overloaded.", "status": "UNAVAILABLE"}}
        )
except Exception:  # versi library berbeda: pakai error umum dengan pesan yang sama
    def error_kuota():
        return Exception("429 RESOURCE_EXHAUSTED: Resource has been exhausted (e.g. check quota).")

    def error_server():
        return Exception("503 UNAVAILABLE: The model is overloaded.")


def gagal(err_fn):
    def _f(*args, **kwargs):
        raise err_fn()
    return _f


KONTEKS_PALSU = {"best_score": 0.8, "is_relevant": True,
                 "context": "Pesanan custom minimal H-3. Harga pasti ditanyakan ke admin."}

SKENARIO = [
    # nama, retrieval, generate, keterangan
    ("Gemini tidak tersedia (server 503)", lambda q: KONTEKS_PALSU, gagal(error_server),
     "Layanan Gemini sedang gangguan"),
    ("Timeout Gemini", lambda q: KONTEKS_PALSU, gagal(lambda: TimeoutError("Request to Gemini timed out")),
     "Gemini tidak merespons dalam batas waktu"),
    ("Kuota API habis (429)", lambda q: KONTEKS_PALSU, gagal(error_kuota),
     "Kuota Gemini habis"),
    ("Jawaban Gemini kosong", lambda q: KONTEKS_PALSU, lambda **k: type("R", (), {"text": ""})(),
     "Gemini membalas tanpa teks"),
    ("Embedding/retrieval gagal", gagal(lambda: ConnectionError("Gagal membuat embedding")), None,
     "Gemini embedding tidak bisa dihubungi"),
    ("Indeks RAG (chroma_db) hilang", gagal(lambda: FileNotFoundError("Collection 'by_ficlo_kb' tidak ditemukan")), None,
     "Folder chroma_db belum dibangun"),
]

# Pertanyaan uji: satu yang punya cadangan FAQ, satu yang tidak.
HASIL_INTENT = {
    "harga custom buket berapa ya?": {
        "intent": "INT-020", "confidence": 0.50, "dialihkan_ke_admin": False,
        "di_luar_topik": False, "escalate": True,
        "jawaban": "Halo Kak! Untuk pesanan custom, admin akan membantu lewat WhatsApp ya.",
    },
    "cara merawat bunga segar gimana?": {
        "intent": "INT-005", "confidence": 0.15, "dialihkan_ke_admin": True,
        "di_luar_topik": False, "escalate": True, "jawaban": "",
    },
}

KATA_BOCOR = ["Traceback", "Exception", "Error", "RESOURCE_EXHAUSTED", "429", "503", "None"]


def nilai(jawaban):
    """Lulus bila jawaban tidak kosong, mengarahkan ke admin/FAQ, dan tidak membocorkan error."""
    if not jawaban or not jawaban.strip():
        return False, "jawaban kosong"
    bocor = [k for k in KATA_BOCOR if k in jawaban]
    if bocor:
        return False, "pesan error terlihat pelanggan: " + ", ".join(bocor)
    if "admin" not in jawaban.lower() and "wa.me/" not in jawaban:
        return False, "tidak mengarahkan ke admin"
    return True, ""


def jalankan_satu(pesan):
    cb.reset_semua_sesi()
    log = io.StringIO()
    mulai = time.perf_counter()
    with redirect_stdout(log):
        jawaban = cb.jawab(pesan)
    durasi = time.perf_counter() - mulai
    jalur = " / ".join(b.strip() for b in log.getvalue().splitlines() if b.strip().startswith(("[ROUTING]", "[RAG")))
    return jawaban, jalur, durasi


def jalankan():
    asli = (cb.retrieve_context, cb.client_gemini.models.generate_content, cb.tanya_intent, cb.URL_INTENT)
    hasil = []
    try:
        # 1-6: Gemini/RAG gagal, model intent normal
        cb.tanya_intent = lambda teks: HASIL_INTENT[teks]
        for nama, retrieval, generate, ket in SKENARIO:
            cb.retrieve_context = retrieval
            if generate is not None:
                cb.client_gemini.models.generate_content = generate
            for pesan in HASIL_INTENT:
                jawaban, jalur, durasi = jalankan_satu(pesan)
                lulus, alasan = nilai(jawaban)
                hasil.append([nama, ket, pesan, jalur, jawaban, f"{durasi:.2f}", "LULUS" if lulus else "GAGAL", alasan])
            cb.client_gemini.models.generate_content = asli[1]

        # 7: API model intent mati DAN Gemini mati (kondisi terburuk)
        cb.tanya_intent = asli[2]
        cb.URL_INTENT = "http://127.0.0.1:9/predict-intent"  # port yang pasti tidak dipakai
        cb.retrieve_context = gagal(error_server)
        for pesan in HASIL_INTENT:
            jawaban, jalur, durasi = jalankan_satu(pesan)
            lulus, alasan = nilai(jawaban)
            hasil.append(["API intent dan Gemini mati", "Server model intent tidak bisa dihubungi, Gemini gangguan",
                          pesan, jalur, jawaban, f"{durasi:.2f}", "LULUS" if lulus else "GAGAL", alasan])
    finally:
        cb.retrieve_context, cb.client_gemini.models.generate_content, cb.tanya_intent, cb.URL_INTENT = asli
        cb.reset_semua_sesi()

    FILE_HASIL.parent.mkdir(exist_ok=True)
    with open(FILE_HASIL, "w", encoding="utf-8-sig", newline="") as f:
        tulis = csv.writer(f)
        tulis.writerow(["skenario", "keterangan", "pertanyaan", "jalur", "jawaban", "detik", "hasil", "alasan"])
        tulis.writerows(hasil)

    for s, _, p, _, jawaban, d, h, a in hasil:
        print(f"{h:5} | {s:36} | {p:34} | {jawaban[:60].replace(chr(10), ' ')}{' | ' + a if a else ''}")
    lulus = sum(r[6] == "LULUS" for r in hasil)
    print(f"\nLulus {lulus} dari {len(hasil)} uji. Hasil lengkap: {FILE_HASIL}")


if __name__ == "__main__":
    jalankan()