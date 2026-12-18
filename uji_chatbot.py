"""
Uji chatbot by.ficlo dengan 30 pertanyaan (5 kelompok sesuai project plan).

Cara pakai (dari folder utama, venv aktif, API intent port 8000 sudah jalan):
    python uji_chatbot.py

Input : data/uji_chatbot.csv
Output: data/hasil_uji_chatbot.csv  (buka di Excel, lalu isi kolom "sesuai" dan "catatan")
"""

import csv
import io
from contextlib import redirect_stdout
from pathlib import Path

import chatbot_florist as cb

ROOT = Path(__file__).resolve().parent
FILE_SOAL = ROOT / "data" / "uji_chatbot.csv"
FILE_HASIL = ROOT / "data" / "hasil_uji_chatbot.csv"


def ambil_log(teks_log, awalan):
    """Mengambil baris log tertentu, mis. [INTENT] atau [ROUTING]."""
    baris = [b.strip() for b in teks_log.splitlines() if b.strip().startswith(awalan)]
    return " / ".join(baris)


def jalankan():
    with open(FILE_SOAL, encoding="utf-8-sig", newline="") as f:
        soal = list(csv.DictReader(f))

    hasil = []
    for s in soal:
        # Setiap pertanyaan diuji sebagai percakapan baru
        cb.reset_semua_sesi()

        tampung = io.StringIO()
        with redirect_stdout(tampung):
            jawaban = cb.jawab(s["pertanyaan"])
        log = tampung.getvalue()

        hasil.append({
            **s,
            "intent": ambil_log(log, "[INTENT]"),
            "routing": ambil_log(log, "[ROUTING]"),
            "jawaban": jawaban,
            "ada_link_wa": "ya" if "wa.me/" in jawaban else "tidak",
            "sesuai": "",   # diisi manual: ya / tidak
            "catatan": "",  # diisi manual bila tidak sesuai
        })
        print(f"{s['id']} selesai | {ambil_log(log, '[INTENT]') or '-'}")

    kolom = list(hasil[0].keys())
    with open(FILE_HASIL, "w", encoding="utf-8-sig", newline="") as f:
        tulis = csv.DictWriter(f, fieldnames=kolom)
        tulis.writeheader()
        tulis.writerows(hasil)

    print(f"\nSelesai. Hasil tersimpan di {FILE_HASIL}")
    print("Buka di Excel, lalu isi kolom 'sesuai' (ya/tidak) dan 'catatan'.")


if __name__ == "__main__":
    jalankan()