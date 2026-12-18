"""
perbandingan.py
Tahap 2: membandingkan beberapa algoritma pada fitur terbaik.

Aturan (ditetapkan sebelum melihat TEST/INDEP):
- Tiap algoritma di-tuning ringan dengan GridSearchCV di TRAIN (grid ditentukan manual).
- Metrik pemilih: CV macro-F1 (5-fold, sama dengan buat_cv()).
- Tie-break: jika selisih CV_F1 < TOL dari yang tertinggi, ambil yang paling sederhana.
- TEST dan INDEP hanya dilaporkan, tidak dipakai untuk memilih.
"""

import numpy as np
from sklearn.base import clone
from sklearn.pipeline import Pipeline
from sklearn.model_selection import GridSearchCV, cross_val_predict
from sklearn.linear_model import LogisticRegression
from sklearn.svm import LinearSVC
from sklearn.naive_bayes import ComplementNB
from sklearn.ensemble import RandomForestClassifier
from sklearn.neural_network import MLPClassifier
from sklearn.metrics import f1_score, accuracy_score

from feature_extraction import make_features
from pipeline_training import buat_cv


TOL = 0.01


# 1. GRID ALGORITMA
# Nilai di tiap grid ditulis dari paling SEDERHANA ke paling KOMPLEKS,
# supaya tie-break "paling sederhana dalam toleransi" bisa dipakai.
ALGORITMA = {
    'Naive Bayes': (
        ComplementNB(),
        {'classifier__alpha': [10, 3, 1, 0.3, 0.1, 0.03, 0.01]}),
    'Logistic Regression': (
        LogisticRegression(max_iter=3000),
        {'classifier__C': [0.1, 0.3, 1, 3, 10, 30, 100]}),
    # LinearSVC sama dengan model baseline. Tidak punya predict_proba;
    # kalau SVM terpilih dan API butuh confidence, bungkus dengan CalibratedClassifierCV.
    'SVM': (
        LinearSVC(max_iter=5000),
        {'classifier__C': [0.1, 0.3, 1, 3, 10, 30, 100]}),
    'Random Forest': (
        RandomForestClassifier(random_state=42),
        {'classifier__max_depth': [5, 10, 20, None]}),
    'Neural Network (MLP)': (
        MLPClassifier(max_iter=800, random_state=42),
        {'classifier__alpha': [3, 1, 0.3, 0.1, 0.01, 1e-3, 1e-4]}),
}

# Urutan kesederhanaan antar algoritma (untuk memilih model terbaik)
URUTAN_SEDERHANA = ['Naive Bayes', 'Logistic Regression', 'SVM',
                    'Random Forest', 'Neural Network (MLP)']


# 2. TUNING + EVALUASI SEMUA ALGORITMA
def bandingkan_algoritma(kind, keywords, tr, te, hd, tol=TOL, kw_weight=1.0):
    """Return (hasil, model_terlatih).

    hasil[nama] = {CV_F1, TEST_F1, INDEP_F1, INDEP_Acc, param}
    model_terlatih[nama] = pipeline yang sudah dilatih pada seluruh TRAIN.
    """
    hasil, model_terlatih = {}, {}

    for nama, (clf, grid) in ALGORITMA.items():
        pipe = Pipeline([
            ('fitur', make_features(kind, keywords, kw_weight)),
            ('classifier', clone(clf)),
        ])

        gs = GridSearchCV(pipe, grid, cv=buat_cv(),
                          scoring='f1_macro', n_jobs=-1, refit=False)
        gs.fit(tr.text, tr.intent)

        # Pilih hyperparameter paling sederhana dalam toleransi dari CV tertinggi
        skor = gs.cv_results_['mean_test_score']
        idx = np.where(skor >= skor.max() - tol)[0].min()
        param = gs.cv_results_['params'][idx]

        # Latih ulang pada seluruh TRAIN dengan hyperparameter terpilih
        pipe.set_params(**param)

        # CV_F1 yang dilaporkan dihitung SAMA seperti baseline
        # (cross_val_predict lalu satu f1_score), supaya bisa dibandingkan.
        pred_cv = cross_val_predict(pipe, tr.text, tr.intent, cv=buat_cv())
        cv_f1 = f1_score(tr.intent, pred_cv, average='macro')

        pipe.fit(tr.text, tr.intent)

        # TEST dan INDEP hanya dilaporkan
        pred_te = pipe.predict(te.text)
        pred_hd = pipe.predict(hd.text)

        hasil[nama] = {
            'CV_F1': cv_f1,
            'TEST_F1': f1_score(te.intent, pred_te, average='macro'),
            'INDEP_F1': f1_score(hd.intent, pred_hd, average='macro'),
            'INDEP_Acc': accuracy_score(hd.intent, pred_hd),
            'param': {k.replace('classifier__', ''): v
                      for k, v in param.items()},
        }
        model_terlatih[nama] = pipe
        print(f'{nama}: {hasil[nama]["param"]}  CV={cv_f1:.3f}')

    return hasil, model_terlatih



# 3. MEMILIH MODEL TERBAIK
def pilih_model_terbaik(hasil, model_terlatih, cv_override=None):
    """Aturan akhir: hanya algoritma yang punya predict_proba (chatbot butuh confidence),
    lalu ambil CV_F1 tertinggi. Untuk algoritma yang acak (MLP), CV bisa diganti dengan
    rata-rata beberapa seed lewat cv_override."""
    cv = {n: (cv_override or {}).get(n, h['CV_F1']) for n, h in hasil.items()}
    layak = [n for n in hasil if hasattr(model_terlatih[n].named_steps['classifier'], 'predict_proba')]
    return max(layak, key=lambda n: cv[n])