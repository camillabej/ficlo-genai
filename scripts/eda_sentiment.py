"""
EDA dataset sentimen by.ficlo.

Cara menjalankan dari folder utama project:
    python -m scripts.eda_sentiment --data data/reviews.csv

Script hanya menganalisis kolom ulasan, sentimen, dan split.
Kolom identitas pelanggan dan metadata lain tidak digunakan untuk training.
"""

from pathlib import Path
import argparse
import re
import unicodedata

import pandas as pd
import matplotlib.pyplot as plt


ROOT = Path(__file__).resolve().parents[1]
LABEL_ORDER = ["negatif", "netral", "positif"]
REQUIRED_COLUMNS = ["ulasan", "sentimen", "split"]


def normalize_review(text):
    text = unicodedata.normalize("NFKC", str(text)).lower()
    text = re.sub(r"https?://\S+|www\.\S+", " ", text)
    text = re.sub(r"<[^>]+>", " ", text)
    return re.sub(r"\s+", " ", text).strip()


def resolve_path(path_value):
    path = Path(path_value)
    return path if path.is_absolute() else ROOT / path


def main():
    parser = argparse.ArgumentParser(description="EDA dataset sentimen by.ficlo")
    parser.add_argument("--data", default="data/reviews.csv")
    args = parser.parse_args()

    data_path = resolve_path(args.data)
    output_dir = ROOT / "reports" / "sentiment_eda"
    output_dir.mkdir(parents=True, exist_ok=True)

    if not data_path.exists():
        raise FileNotFoundError(
            f"Dataset tidak ditemukan: {data_path}\n"
            "Letakkan CSV di data/reviews.csv atau sesuaikan argumen --data."
        )

    df = pd.read_csv(data_path, encoding="utf-8-sig")

    missing_columns = [col for col in REQUIRED_COLUMNS if col not in df.columns]
    if missing_columns:
        raise ValueError(f"Kolom wajib tidak ditemukan: {missing_columns}")

    print("=" * 65)
    print("EDA DATASET SENTIMEN - BY.FICLO")
    print("=" * 65)
    print(f"Lokasi dataset : {data_path}")
    print(f"Ukuran data    : {df.shape[0]} baris x {df.shape[1]} kolom")
    print(f"Kolom          : {df.columns.tolist()}")

    print("\n[1] Missing values pada kolom penting")
    print(df[REQUIRED_COLUMNS].isna().sum().to_string())

    df["sentimen"] = df["sentimen"].astype(str).str.strip().str.lower()
    df["split"] = df["split"].astype(str).str.strip().str.lower()
    df["ulasan_normalized"] = df["ulasan"].map(normalize_review)

    print("\n[2] Distribusi sentimen")
    sentiment_counts = (
        df["sentimen"]
        .value_counts()
        .reindex(LABEL_ORDER, fill_value=0)
        .rename_axis("sentimen")
        .reset_index(name="jumlah")
    )
    sentiment_counts["persentase"] = (
        sentiment_counts["jumlah"] / max(len(df), 1) * 100
    ).round(2)
    print(sentiment_counts.to_string(index=False))

    print("\n[3] Distribusi split")
    split_counts = df["split"].value_counts().rename_axis("split").reset_index(name="jumlah")
    split_counts["persentase"] = (
        split_counts["jumlah"] / max(len(df), 1) * 100
    ).round(2)
    print(split_counts.to_string(index=False))

    print("\n[4] Distribusi sentimen berdasarkan split")
    split_label = pd.crosstab(df["split"], df["sentimen"])
    print(split_label.to_string())

    print("\n[5] Pemeriksaan duplikasi")
    print(f"Duplikasi review_id (jika kolom tersedia): "
          f"{df['review_id'].duplicated().sum() if 'review_id' in df.columns else 'tidak ada kolom'}")
    print(f"Duplikasi teks persis: {df['ulasan'].astype(str).duplicated().sum()}")
    print(f"Duplikasi teks setelah normalisasi: {df['ulasan_normalized'].duplicated().sum()}")

    split_conflicts = (
        df.groupby("ulasan_normalized")["split"].nunique().gt(1).sum()
    )
    print(f"Teks sama yang tersebar di lebih dari satu split: {split_conflicts}")

    print("\n[6] Statistik panjang ulasan")
    df["panjang_karakter"] = df["ulasan"].astype(str).str.len()
    df["jumlah_kata_hitung"] = df["ulasan"].astype(str).str.split().str.len()
    print(df["panjang_karakter"].describe().round(2).to_string())
    print("\nRata-rata jumlah kata berdasarkan sentimen:")
    print(df.groupby("sentimen")["jumlah_kata_hitung"].mean().round(2).to_string())

    # Simpan ringkasan tabel untuk dokumentasi EDA.
    sentiment_counts.to_csv(output_dir / "distribusi_sentimen.csv", index=False)
    split_counts.to_csv(output_dir / "distribusi_split.csv", index=False)
    split_label.to_csv(output_dir / "sentimen_per_split.csv")

    # Grafik 1: jumlah setiap kelas.
    fig, ax = plt.subplots(figsize=(8, 5))
    ax.bar(sentiment_counts["sentimen"], sentiment_counts["jumlah"])
    ax.set_title("Distribusi Label Sentimen")
    ax.set_xlabel("Sentimen")
    ax.set_ylabel("Jumlah ulasan")
    ax.grid(axis="y", alpha=0.25)
    fig.tight_layout()
    fig.savefig(output_dir / "distribusi_sentimen.png", dpi=160)
    plt.close(fig)

    # Grafik 2: jumlah kelas dalam setiap split.
    fig, ax = plt.subplots(figsize=(9, 5))
    split_label.reindex(columns=LABEL_ORDER).plot(kind="bar", ax=ax)
    ax.set_title("Distribusi Sentimen pada Train, Validation, dan Test")
    ax.set_xlabel("Split")
    ax.set_ylabel("Jumlah ulasan")
    ax.legend(title="Sentimen")
    ax.grid(axis="y", alpha=0.25)
    fig.tight_layout()
    fig.savefig(output_dir / "sentimen_per_split.png", dpi=160)
    plt.close(fig)

    # Grafik 3: panjang teks.
    fig, ax = plt.subplots(figsize=(8, 5))
    for label in LABEL_ORDER:
        values = df.loc[df["sentimen"] == label, "panjang_karakter"]
        if not values.empty:
            ax.hist(values, bins=20, alpha=0.45, label=label)
    ax.set_title("Distribusi Panjang Teks Ulasan")
    ax.set_xlabel("Panjang ulasan (karakter)")
    ax.set_ylabel("Frekuensi")
    ax.legend(title="Sentimen")
    ax.grid(axis="y", alpha=0.25)
    fig.tight_layout()
    fig.savefig(output_dir / "panjang_ulasan.png", dpi=160)
    plt.close(fig)

    print(f"\n[SELESAI] Grafik dan ringkasan disimpan di: {output_dir}")


if __name__ == "__main__":
    main()
