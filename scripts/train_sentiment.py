"""
Training dan evaluasi Model Sentimen by.ficlo.

Cara menjalankan dari folder utama project:
    python -m scripts.train_sentiment --data data/reviews.csv

Strategi:
1. Train digunakan untuk melatih kandidat model.
2. Validation digunakan untuk memilih model berdasarkan macro-F1.
3. Model terpilih dilatih ulang menggunakan train + validation.
4. Test digunakan satu kali untuk evaluasi final.
5. Hanya kolom ulasan yang dipakai sebagai fitur; metadata dan rating
   tidak digunakan untuk mencegah data leakage.
"""

from pathlib import Path
import argparse
import json
import warnings

import joblib
import pandas as pd
import matplotlib.pyplot as plt

from sklearn.pipeline import Pipeline, FeatureUnion
from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.linear_model import LogisticRegression
from sklearn.naive_bayes import ComplementNB
from sklearn.metrics import (
    accuracy_score,
    f1_score,
    classification_report,
    ConfusionMatrixDisplay,
)

from model_sentiment.preprocessing import normalize_review


ROOT = Path(__file__).resolve().parents[1]
LABEL_ORDER = ["negatif", "netral", "positif"]
REQUIRED_COLUMNS = ["ulasan", "sentimen", "split"]


def resolve_path(path_value):
    path = Path(path_value)
    return path if path.is_absolute() else ROOT / path


def build_features():
    """Gabungkan fitur kata dan karakter untuk menangani variasi bahasa."""
    return FeatureUnion([
        (
            "word_tfidf",
            TfidfVectorizer(
                analyzer="word",
                ngram_range=(1, 2),
                min_df=2,
                max_features=30000,
                sublinear_tf=True,
                strip_accents="unicode",
            ),
        ),
        (
            "char_tfidf",
            TfidfVectorizer(
                analyzer="char_wb",
                ngram_range=(3, 5),
                min_df=2,
                max_features=50000,
                sublinear_tf=True,
            ),
        ),
    ])


def build_candidates():
    """Kandidat model yang memiliki predict_proba untuk endpoint API."""
    candidates = {
        "Logistic Regression": Pipeline([
            ("features", build_features()),
            (
                "classifier",
                LogisticRegression(
                    C=2.0,
                    max_iter=3000,
                    class_weight="balanced",
                    random_state=42,
                ),
            ),
        ]),
        "Complement Naive Bayes": Pipeline([
            ("features", build_features()),
            ("classifier", ComplementNB(alpha=0.5)),
        ]),
    }
    return candidates


def evaluate(y_true, y_pred):
    return {
        "accuracy": float(accuracy_score(y_true, y_pred)),
        "macro_f1": float(f1_score(y_true, y_pred, average="macro")),
        "classification_report": classification_report(
            y_true,
            y_pred,
            labels=LABEL_ORDER,
            target_names=LABEL_ORDER,
            output_dict=True,
            zero_division=0,
        ),
    }


def main():
    parser = argparse.ArgumentParser(description="Training Model Sentimen by.ficlo")
    parser.add_argument("--data", default="data/reviews.csv")
    parser.add_argument("--model-output", default="model/sentiment_model.joblib")
    args = parser.parse_args()

    data_path = resolve_path(args.data)
    model_path = resolve_path(args.model_output)
    report_dir = ROOT / "reports" / "sentiment"
    report_dir.mkdir(parents=True, exist_ok=True)
    model_path.parent.mkdir(parents=True, exist_ok=True)

    if not data_path.exists():
        raise FileNotFoundError(
            f"Dataset tidak ditemukan: {data_path}. "
            "Pastikan CSV berada di data/reviews.csv."
        )

    df = pd.read_csv(data_path, encoding="utf-8-sig")

    missing_columns = [col for col in REQUIRED_COLUMNS if col not in df.columns]
    if missing_columns:
        raise ValueError(f"Kolom wajib tidak ditemukan: {missing_columns}")

    # Gunakan hanya tiga kolom yang diperlukan.
    data = df[REQUIRED_COLUMNS].copy()
    data["ulasan"] = data["ulasan"].fillna("").map(normalize_review)
    data["sentimen"] = data["sentimen"].astype(str).str.strip().str.lower()
    data["split"] = data["split"].astype(str).str.strip().str.lower()

    # Buang baris yang teksnya kosong atau labelnya kosong.
    before = len(data)
    data = data[
        data["ulasan"].ne("")
        & data["sentimen"].ne("")
        & data["sentimen"].ne("nan")
    ].copy()
    dropped = before - len(data)

    unexpected_labels = sorted(set(data["sentimen"]) - set(LABEL_ORDER))
    if unexpected_labels:
        raise ValueError(
            f"Label tidak dikenal: {unexpected_labels}. "
            f"Label yang didukung: {LABEL_ORDER}"
        )

    valid_splits = {"train", "validation", "test"}
    unexpected_splits = sorted(set(data["split"]) - valid_splits)
    if unexpected_splits:
        raise ValueError(
            f"Nilai split tidak dikenal: {unexpected_splits}. "
            f"Gunakan: {sorted(valid_splits)}"
        )

    # Periksa potensi leakage: teks ulasan yang sama tidak boleh
    # tersebar antara train, validation, dan test.
    split_count_per_text = data.groupby("ulasan")["split"].nunique()
    leakage_count = int((split_count_per_text > 1).sum())
    if leakage_count:
        raise ValueError(
            f"Ditemukan {leakage_count} teks ulasan yang muncul pada lebih "
            "dari satu split. Perbaiki pembagian data sebelum training."
        )

    train = data[data["split"] == "train"]
    validation = data[data["split"] == "validation"]
    test = data[data["split"] == "test"]

    if train.empty or validation.empty or test.empty:
        raise ValueError(
            "Train, validation, dan test harus tersedia dan tidak kosong."
        )

    for split_name, part in [
        ("train", train),
        ("validation", validation),
        ("test", test),
    ]:
        missing_labels = sorted(set(LABEL_ORDER) - set(part["sentimen"]))
        if missing_labels:
            raise ValueError(
                f"Split {split_name} tidak memiliki kelas: {missing_labels}"
            )

    print("=" * 70)
    print("TRAINING MODEL SENTIMEN - BY.FICLO")
    print("=" * 70)
    print(f"Total data digunakan : {len(data)}")
    print(f"Baris kosong dibuang: {dropped}")
    print(f"Train                : {len(train)}")
    print(f"Validation           : {len(validation)}")
    print(f"Test                 : {len(test)}")
    print("\nDistribusi label:")
    print(data.groupby(["split", "sentimen"]).size().unstack(fill_value=0).to_string())

    X_train = train["ulasan"]
    y_train = train["sentimen"]
    X_val = validation["ulasan"]
    y_val = validation["sentimen"]

    # 1. Bandingkan kandidat menggunakan validation, bukan test.
    validation_results = {}
    candidate_models = build_candidates()

    for name, model in candidate_models.items():
        print(f"\n[TRAIN] Melatih {name} ...")
        model.fit(X_train, y_train)
        predictions = model.predict(X_val)
        metrics = evaluate(y_val, predictions)
        validation_results[name] = metrics

        print(
            f"[VALIDATION] {name}: "
            f"Accuracy={metrics['accuracy']:.4f}, "
            f"Macro-F1={metrics['macro_f1']:.4f}"
        )

    # Pilih macro-F1 tertinggi; accuracy menjadi tie-break.
    best_name = max(
        validation_results,
        key=lambda name: (
            validation_results[name]["macro_f1"],
            validation_results[name]["accuracy"],
        ),
    )
    print(f"\n[MODEL TERPILIH] {best_name}")

    # 2. Latih ulang model terpilih menggunakan train + validation.
    train_validation = pd.concat([train, validation], ignore_index=True)
    X_train_final = train_validation["ulasan"]
    y_train_final = train_validation["sentimen"]

    final_model = build_candidates()[best_name]
    print("\n[TRAIN FINAL] Melatih ulang dengan train + validation ...")
    final_model.fit(X_train_final, y_train_final)

    # 3. Evaluasi final pada test yang belum dipakai untuk memilih model.
    X_test = test["ulasan"]
    y_test = test["sentimen"]
    test_predictions = final_model.predict(X_test)
    test_metrics = evaluate(y_test, test_predictions)

    print("\n[HASIL TEST FINAL]")
    print(f"Accuracy : {test_metrics['accuracy']:.4f}")
    print(f"Macro-F1 : {test_metrics['macro_f1']:.4f}")
    print("\nClassification Report:")
    print(
        classification_report(
            y_test,
            test_predictions,
            labels=LABEL_ORDER,
            target_names=LABEL_ORDER,
            zero_division=0,
        )
    )

    # 4. Simpan model final.
    joblib.dump(final_model, model_path)

    # 5. Simpan ringkasan evaluasi.
    report = {
        "dataset": str(data_path.relative_to(ROOT)),
        "total_rows_used": int(len(data)),
        "split_counts": {
            "train": int(len(train)),
            "validation": int(len(validation)),
            "test": int(len(test)),
        },
        "label_order": LABEL_ORDER,
        "selected_model": best_name,
        "selection_metric": "validation_macro_f1",
        "validation_results": {
            name: {
                "accuracy": metrics["accuracy"],
                "macro_f1": metrics["macro_f1"],
            }
            for name, metrics in validation_results.items()
        },
        "test_metrics": test_metrics,
        "feature_source": "ulasan only",
        "excluded_columns": [
            "rating",
            "skor_sentimen",
            "sentimen_per_aspek",
            "aspek_utama",
            "aspek_terkait",
            "nama_pelanggan",
            "kota",
            "produk",
            "platform",
            "other metadata columns",
        ],
        "note": (
            "Dataset dummy. Hasil evaluasi tidak dapat dianggap sebagai "
            "performa final pada ulasan pelanggan asli."
        ),
    }

    report_path = report_dir / "sentiment_evaluation.json"
    report_path.write_text(
        json.dumps(report, ensure_ascii=False, indent=2),
        encoding="utf-8",
    )

    # 6. Simpan confusion matrix test.
    fig, ax = plt.subplots(figsize=(7, 6))
    ConfusionMatrixDisplay.from_predictions(
        y_test,
        test_predictions,
        labels=LABEL_ORDER,
        display_labels=LABEL_ORDER,
        values_format="d",
        ax=ax,
    )
    ax.set_title(f"Confusion Matrix - {best_name} (Test)")
    fig.tight_layout()
    fig.savefig(report_dir / "confusion_matrix_test.png", dpi=160)
    plt.close(fig)

    print("\n[BERHASIL]")
    print(f"Model tersimpan : {model_path}")
    print(f"Laporan evaluasi: {report_path}")
    print(f"Confusion matrix: {report_dir / 'confusion_matrix_test.png'}")
    print("\nModel siap digunakan oleh model_sentiment/predict.py")


if __name__ == "__main__":
    main()
