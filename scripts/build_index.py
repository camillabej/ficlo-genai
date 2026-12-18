
import os
import re
from pathlib import Path

import chromadb
from dotenv import load_dotenv
from google import genai
from google.genai import types


# ============================================================
# 1. KONFIGURASI PROJECT
# ============================================================

ROOT = Path(__file__).resolve().parents[1]

KB_PATH = ROOT / "data" / "florist_kb.md"
CHROMA_PATH = ROOT / "chroma_db"

COLLECTION_NAME = "by_ficlo_kb"

EMBEDDING_MODEL = "gemini-embedding-001"

MAX_CHUNK_SIZE = 1000
BATCH_SIZE = 16


# ============================================================
# 2. SETUP GEMINI API
# ============================================================

load_dotenv(ROOT / ".env")

API_KEY = os.getenv("GEMINI_API_KEY")

if not API_KEY:
    raise ValueError(
        "GEMINI_API_KEY tidak ditemukan. "
        "Periksa file .env pada folder utama project."
    )

client_gemini = genai.Client(api_key=API_KEY)


# ============================================================
# 3. MEMBACA KNOWLEDGE BASE
# ============================================================

def baca_knowledge_base():
    """Membaca file Markdown Knowledge Base."""

    if not KB_PATH.exists():
        raise FileNotFoundError(
            f"Knowledge Base tidak ditemukan: {KB_PATH}"
        )

    content = KB_PATH.read_text(encoding="utf-8").strip()

    if not content:
        raise ValueError("Knowledge Base masih kosong.")

    print(f"[INFO] File KB: {KB_PATH.name}")
    print(f"[INFO] Panjang teks: {len(content)} karakter")

    return content


# ============================================================
# 4. MEMECAH TEKS PANJANG
# ============================================================

def pecah_teks_panjang(teks, batas):
    """Memecah teks berdasarkan kata agar tidak terpotong sembarang."""

    kata = teks.split()
    hasil = []
    sementara = []

    for item in kata:

        calon = " ".join(sementara + [item])

        if len(calon) > batas and sementara:
            hasil.append(" ".join(sementara))
            sementara = [item]
        else:
            sementara.append(item)

    if sementara:
        hasil.append(" ".join(sementara))

    return hasil


# ============================================================
# 5. CHUNKING KNOWLEDGE BASE
# ============================================================

def chunk_knowledge_base(content):
    """
    Memecah Knowledge Base berdasarkan heading dan paragraf.
    Setiap chunk tetap menyimpan judul section sebagai konteks.
    """

    sections = []

    judul = "Informasi Umum"
    baris = []

    # Membaca heading Markdown
    for line in content.splitlines():

        header = re.match(r"^#{1,6}\s+(.+)$", line.strip())

        if header:

            if baris:
                sections.append((judul, "\n".join(baris)))
                baris = []

            judul = header.group(1).strip()

        else:
            baris.append(line)

    if baris:
        sections.append((judul, "\n".join(baris)))

    documents = []
    metadatas = []

    # Memproses setiap section
    for nama_section, isi_section in sections:

        paragraphs = [
            p.strip()
            for p in re.split(r"\n\s*\n", isi_section)
            if p.strip()
        ]

        current_chunk = []

        for paragraph in paragraphs:

            pieces = pecah_teks_panjang(
                paragraph,
                MAX_CHUNK_SIZE
            )

            for piece in pieces:

                calon = "\n\n".join(
                    current_chunk + [piece]
                )

                panjang = len(nama_section) + len(calon) + 2

                if current_chunk and panjang > MAX_CHUNK_SIZE:

                    # Simpan chunk sebelumnya
                    documents.append(
                        nama_section + "\n\n"
                        + "\n\n".join(current_chunk)
                    )

                    metadatas.append({
                        "source": "florist_kb.md",
                        "section": nama_section
                    })

                    current_chunk = [piece]

                else:
                    current_chunk.append(piece)

        # Simpan chunk terakhir
        if current_chunk:

            documents.append(
                nama_section + "\n\n"
                + "\n\n".join(current_chunk)
            )

            metadatas.append({
                "source": "florist_kb.md",
                "section": nama_section
            })

    if not documents:
        raise ValueError("Tidak ada chunk yang berhasil dibuat.")

    print(f"[INFO] Total section: {len(sections)}")
    print(f"[INFO] Total chunk: {len(documents)}")

    return documents, metadatas


# ============================================================
# 6. MEMBUAT EMBEDDING DENGAN GEMINI
# ============================================================

def buat_embedding(documents):
    """Mengubah setiap chunk menjadi representasi vektor."""

    semua_embedding = []

    for i in range(0, len(documents), BATCH_SIZE):

        batch = documents[i:i + BATCH_SIZE]

        print(
            f"[INFO] Membuat embedding "
            f"{min(i + BATCH_SIZE, len(documents))}"
            f"/{len(documents)}"
        )

        response = client_gemini.models.embed_content(
            model=EMBEDDING_MODEL,
            contents=batch,
            config=types.EmbedContentConfig(
                task_type="RETRIEVAL_DOCUMENT"
            )
        )

        if not response.embeddings:
            raise RuntimeError(
                "Gemini tidak menghasilkan embedding."
            )

        embedding_batch = [
            item.values
            for item in response.embeddings
        ]

        if len(embedding_batch) != len(batch):
            raise RuntimeError(
                "Jumlah embedding tidak sesuai jumlah dokumen."
            )

        semua_embedding.extend(embedding_batch)

    return semua_embedding


# ============================================================
# 7. MENYIMPAN KE CHROMADB
# ============================================================

def simpan_ke_chromadb(documents, embeddings, metadatas):
    """Menyimpan dokumen dan embedding ke Vector Database."""

    CHROMA_PATH.mkdir(
        parents=True,
        exist_ok=True
    )

    db_client = chromadb.PersistentClient(
        path=str(CHROMA_PATH)
    )

    # Periksa collection yang sudah tersedia
    existing = db_client.list_collections()

    existing_names = {
        item if isinstance(item, str) else item.name
        for item in existing
    }

    # Bangun ulang collection khusus Knowledge Base ini
    if COLLECTION_NAME in existing_names:

        db_client.delete_collection(
            name=COLLECTION_NAME
        )

        print("[INFO] Collection lama dihapus.")

    collection = db_client.create_collection(
        name=COLLECTION_NAME,
        metadata={
            "hnsw:space": "cosine"
        }
    )

    ids = [
        f"kb-{i:04d}"
        for i in range(len(documents))
    ]

    collection.add(
        ids=ids,
        documents=documents,
        embeddings=embeddings,
        metadatas=metadatas
    )

    print("\n[BERHASIL] Data tersimpan di ChromaDB!")
    print(f"[INFO] Collection : {COLLECTION_NAME}")
    print(f"[INFO] Jumlah data : {collection.count()}")
    print(f"[INFO] Database    : {CHROMA_PATH}")

    return collection


# ============================================================
# 8. MAIN PROGRAM
# ============================================================

def main():

    print("=" * 55)
    print("BUILD KNOWLEDGE BASE INDEX - BY.FICLO")
    print("=" * 55)

    # Membaca Knowledge Base
    content = baca_knowledge_base()

    # Melakukan chunking
    documents, metadatas = chunk_knowledge_base(content)

    # Membuat embedding
    print("\n[INFO] Menghubungi Gemini Embedding API...")

    embeddings = buat_embedding(documents)

    # Validasi hasil embedding
    if len(documents) != len(embeddings):
        raise ValueError(
            "Jumlah dokumen dan embedding tidak sama."
        )

    # Menyimpan data ke ChromaDB
    simpan_ke_chromadb(
        documents,
        embeddings,
        metadatas
    )

    print("\n" + "=" * 55)
    print("BUILD INDEX SELESAI!")
    print("=" * 55)


if __name__ == "__main__":

    try:
        main()

    except Exception as e:
        print("\n[ERROR] Build Index gagal!")
        print(f"Detail: {e}")
        raise
