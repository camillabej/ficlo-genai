import sys, re, json, os
import pandas as pd
import openpyxl
from sklearn.model_selection import train_test_split

ROOT = os.path.dirname(os.path.abspath(__file__))
DATA = os.path.join(ROOT, 'data')
MODEL = os.path.join(ROOT, 'model')
sys.path.insert(0, DATA)
sys.path.insert(0, ROOT)
from augment import AUG, HARD, UNCOVERED

# PENTING: pastikan ini file Excel versi REVISI (20 intent), bukan template lama.
XLSX = os.path.join(DATA, 'Dataset_Chatbot_AI_Toko_Revisi.xlsx')

os.makedirs(DATA, exist_ok=True)
os.makedirs(MODEL, exist_ok=True)


def norm(x):
    """Normalisasi untuk dedupe: huruf kecil, tanpa tanda baca, spasi rapi."""
    return re.sub(r'[^a-z0-9 ]', '', re.sub(r'\s+', ' ', str(x).lower())).strip()


wb = openpyxl.load_workbook(XLSX)
ws = wb['2_KNOWLEDGE_FAQ']

recs = []
kw = {}
faq = {}

for r in ws.iter_rows(min_row=5, max_row=ws.max_row, values_only=True):
    if not r[0] or not str(r[0]).startswith('INT-'):
        continue
    iid, kat, trg, var, key, ans, esc, act = r[:8]
    if act != 'Aktif':
        continue
    kw[iid] = [k.strip() for k in str(key or '').split(',') if k.strip()]
    faq[iid] = {"kategori": kat, "answer": ans, "escalate": esc == 'Ya'}
    for s in str(var or '').split('|'):
        if s.strip():
            recs.append((s.strip(), iid, 'sheet_faq'))

for i, L in AUG.items():
    for s in L:
        if str(s).strip():
            recs.append((str(s).strip(), i, 'augment'))

df = pd.DataFrame(recs, columns=['text', 'intent', 'source'])
df['k'] = df.text.map(norm)

# sheet 4: kalimat TEST resmi tidak boleh bocor ke training
s4 = [r for r in wb['4_DATA_SPLIT_AI'].iter_rows(min_row=5, values_only=True) if r[0]]
test_s4 = {norm(r[1]) for r in s4 if 'TEST' in str(r[3])}

# HARD dan UNCOVERED juga tidak boleh bocor ke training
hard_keys = {norm(s) for L in HARD.values() for s in L}
unc_keys = {norm(s) for s in UNCOVERED}

# cek konflik label: kalimat sama (setelah normalisasi) tapi intent beda
chk = pd.concat([
    df[['k', 'intent', 'text']],
    pd.DataFrame([(norm(s), i, s) for i, L in HARD.items() for s in L], columns=['k', 'intent', 'text']),
    pd.DataFrame([(norm(s), 'UNCOVERED', s) for s in UNCOVERED], columns=['k', 'intent', 'text']),
], ignore_index=True)
n_int = chk.groupby('k').intent.nunique()
conf = n_int[n_int > 1].index
if len(conf):
    detail = [f"{g.text.iloc[0]!r} -> {sorted(g.intent.unique())}"
              for _, g in chk[chk.k.isin(conf)].groupby('k')]
    raise ValueError(f"Konflik label pada {len(detail)} kalimat:\n" + "\n".join(detail[:20]))

n0 = len(df)
df = df.drop_duplicates('k')
n1 = len(df)
df = df[~df.k.isin(test_s4 | hard_keys | unc_keys)].drop(columns='k').reset_index(drop=True)
print(f"pool {n0} -> {n1} (dedupe) -> {len(df)} (blokir test/HARD/UNCOVERED)")

tr, te = train_test_split(df, test_size=0.2, stratify=df.intent, random_state=42)
tr = tr.assign(split='TRAIN')
te = te.assign(split='TEST')

hard = pd.DataFrame(
    [(s, i, 'hard_independent') for i, L in HARD.items() for s in L],
    columns=['text', 'intent', 'source']).assign(split='TEST_INDEPENDEN')
unc = pd.DataFrame(
    [(s, 'UNCOVERED', 'uncovered_probe') for s in UNCOVERED],
    columns=['text', 'intent', 'source']).assign(split='PROBE_FALLBACK')

full = pd.concat([tr, te, hard, unc], ignore_index=True)
full.to_csv(os.path.join(DATA, 'intent_dataset.csv'), index=False)

with open(os.path.join(DATA, 'keywords.json'), 'w', encoding='utf-8') as f:
    json.dump(kw, f, ensure_ascii=False, indent=1)

faq["INT-001"]["answer_open"] = (
    "Halo Kak! Terima kasih sudah menghubungi by.ficlo. Saat ini toko kami BUKA. "
    "Jam operasional kami Senin - Sabtu pukul 08.00 - 20.00 WIB, dan libur pada hari Minggu & tanggal merah.\n"
    "Kakak bisa melihat katalog dan membuat pesanan lewat website. Pesanan yang masuk sebelum pukul 14.00 WIB "
    "diproses sesuai jadwal kirim yang Kakak pilih, sedangkan setelah pukul 14.00 WIB dijadwalkan untuk hari berikutnya.")
faq["FALLBACK"] = {
    "answer": "Mohon maaf Kak, pertanyaan tersebut belum bisa kami jawab otomatis. "
              "Silakan klik tombol Hubungi Admin via WhatsApp agar admin by.ficlo dapat membantu langsung.",
    "escalate": True}

with open(os.path.join(MODEL, 'faq_answers.json'), 'w', encoding='utf-8') as f:
    json.dump(faq, f, ensure_ascii=False, indent=1)

print(full.groupby('split').size())
print(tr.intent.value_counts().sort_index().to_dict())