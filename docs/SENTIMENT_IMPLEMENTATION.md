# Implementasi Model Sentimen by.ficlo

## 1. Persiapan dataset

Salin `Dataset_Ulasan_ByFiclo.csv` ke folder `data/`, lalu ubah namanya menjadi:

`data/reviews.csv`

Kolom yang digunakan:
- `ulasan`: fitur teks.
- `sentimen`: target label (`positif`, `netral`, `negatif`).
- `split`: pembagian `train`, `validation`, `test` dari tim Data Science.

Kolom lain tidak digunakan sebagai fitur model. Khususnya `rating`, `skor_sentimen`,
`sentimen_per_aspek`, dan metadata lain dikecualikan untuk menghindari data leakage.

## 2. Struktur file

Tambahkan file berikut ke project:

```text
scripts/
    eda_sentiment.py
    train_sentiment.py

model_sentiment/
    __init__.py
    preprocessing.py
    predict.py

data/
    reviews.csv

model/
    sentiment_model.joblib       # otomatis dibuat setelah training

reports/
    sentiment_eda/               # otomatis dibuat oleh EDA
    sentiment/                   # otomatis dibuat oleh training
```

## 3. Jalankan EDA

Dari folder utama project:

```powershell
& ".\.venv-1\Scripts\python.exe" -m scripts.eda_sentiment --data data/reviews.csv
```

Hasil EDA tersimpan di `reports/sentiment_eda/`.

## 4. Training dan evaluasi

```powershell
& ".\.venv-1\Scripts\python.exe" -m scripts.train_sentiment --data data/reviews.csv
```

Training membandingkan Logistic Regression dan Complement Naive Bayes menggunakan
validation macro-F1. Model terpilih dilatih ulang dengan train + validation.
Test hanya digunakan untuk evaluasi final.

Artefak yang dihasilkan:
- `model/sentiment_model.joblib`
- `reports/sentiment/sentiment_evaluation.json`
- `reports/sentiment/confusion_matrix_test.png`

## 5. Integrasi ke FastAPI

Tambahkan import berikut di `main.py`:

```python
from model_sentiment.predict import prediksi_sentimen
```

Tambahkan model request/response:

```python
class PermintaanSentimen(BaseModel):
    ulasan: str = Field(..., min_length=1, max_length=2000)

    @field_validator("ulasan")
    @classmethod
    def validasi_ulasan(cls, v):
        v = v.strip()
        if not v:
            raise ValueError("Ulasan tidak boleh kosong.")
        return v


class HasilSentimen(BaseModel):
    sentimen: str
    confidence: float
    probabilitas: dict[str, float]
```

Tambahkan endpoint:

```python
@app.post("/v1/sentiment", response_model=HasilSentimen)
def sentiment(req: PermintaanSentimen):
    try:
        hasil = prediksi_sentimen(req.ulasan)
        return HasilSentimen(**hasil)
    except FileNotFoundError as e:
        raise HTTPException(status_code=503, detail=str(e))
    except ValueError as e:
        raise HTTPException(status_code=422, detail=str(e))
    except Exception:
        raise HTTPException(
            status_code=500,
            detail="Model sentimen gagal memproses ulasan."
        )
```

## 6. Uji endpoint

Jalankan:

```powershell
& ".\.venv-1\Scripts\python.exe" -m uvicorn main:app --host 127.0.0.1 --port 8000
```

Buka `http://127.0.0.1:8000/docs`, lalu uji `POST /v1/sentiment` dengan:

```json
{
  "ulasan": "Buketnya cantik banget dan pengirimannya cepat!"
}
```

Response berbentuk:

```json
{
  "sentimen": "positif",
  "confidence": 0.9,
  "probabilitas": {
    "negatif": 0.02,
    "netral": 0.08,
    "positif": 0.9
  }
}
```

Angka probabilitas di atas hanya contoh format response, bukan hasil training aktual.

## 7. Catatan evaluasi dan penggunaan

Dataset ini adalah dataset dummy. Jangan mengklaim skor evaluasi sebagai performa pada
ulasan pelanggan nyata. Sebelum produksi, lakukan pengujian ulang menggunakan data
asli yang representatif dan periksa kualitas labelnya.

Model hanya menggunakan teks `ulasan`; jangan tambahkan rating atau kolom yang sudah
mengandung label sentimen sebagai fitur.
