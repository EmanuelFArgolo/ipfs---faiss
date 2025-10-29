import faiss
import pickle
import numpy as np
import os
from pathlib import Path
from sklearn.feature_extraction.text import HashingVectorizer
from PyPDF2 import PdfReader
from docx import Document

# Escolher método de vetorização via variável de ambiente
USE_MINILM = os.getenv("USE_MINILM", "false").lower() == "true"

if USE_MINILM:
    from sentence_transformers import SentenceTransformer

    print("🚀 Usando MiniLM (sentence-transformers) para embeddings semânticos")
    model = SentenceTransformer('paraphrase-MiniLM-L6-v2')  # Modelo leve: 80MB, 384 dimensões
    VECTOR_SIZE = 384
else:
    print("⚡ Usando HashingVectorizer (rápido, sem download)")
    VECTOR_SIZE = 8192
    vectorizer = HashingVectorizer(n_features=VECTOR_SIZE, norm="l2", alternate_sign=False, ngram_range=(1, 2))


def read_txt(path: Path) -> str:
    return path.read_text(encoding="utf-8", errors="ignore")


def read_pdf(path: Path) -> str:
    reader = PdfReader(path)
    text = ""
    for page in reader.pages:
        extracted = page.extract_text()
        if extracted:
            text += extracted + "\n"
    return text


def read_docx(path: Path) -> str:
    doc = Document(path)
    return "\n".join([para.text for para in doc.paragraphs])


def extract_text(file_path: Path) -> str:
    suffix = file_path.suffix.lower()
    try:
        if suffix == ".txt":
            return read_txt(file_path)
        elif suffix == ".pdf":
            return read_pdf(file_path)
        elif suffix == ".docx":
            return read_docx(file_path)
        elif suffix == ".md":
            return read_txt(file_path)
        else:
            return ""
    except Exception as e:
        print(f"⚠️ Erro ao processar {file_path}: {e}")
        return ""


def chunk_text(text: str, max_len: int = 1000) -> list[str]:
    """Divide texto longo em partes menores (opcional, mas recomendado)."""
    if len(text) <= max_len:
        return [text] if text.strip() else []
    chunks = []
    lines = text.splitlines()
    current = []
    current_len = 0
    for line in lines:
        if current_len + len(line) > max_len and current:
            chunks.append("\n".join(current))
            current = [line]
            current_len = len(line)
        else:
            current.append(line)
            current_len += len(line)
    if current:
        chunks.append("\n".join(current))
    return [c for c in chunks if c.strip()]


class FAISSIndexer:
    def __init__(self, data_dir: str, index_path: str, meta_path: str):
        self.data_dir = Path(data_dir)
        self.index_path = index_path
        self.meta_path = meta_path

    def index(self):
        all_chunks = []
        all_metadatas = []

        supported_ext = {".txt", ".md", ".pdf", ".docx"}

        for file_path in self.data_dir.rglob("*"):
            if not file_path.is_file():
                continue
            if file_path.suffix.lower() not in supported_ext:
                continue

            print(f"📄 Processando: {file_path}")
            text = extract_text(file_path)
            if not text.strip():
                continue

            chunks = chunk_text(text)
            rel_path = str(file_path.relative_to(self.data_dir))
            for chunk in chunks:
                all_chunks.append(chunk)
                all_metadatas.append({"source": rel_path, "text": chunk})

        if not all_chunks:
            raise ValueError("Nenhum documento válido encontrado.")

        # Vetorização
        if USE_MINILM:
            print("🔢 Convertendo texto em vetores (MiniLM - embeddings semânticos)...")
            vectors = model.encode(all_chunks, convert_to_numpy=True, show_progress_bar=True).astype("float32")
        else:
            print("🔢 Convertendo texto em vetores (hashing)...")
            vectors = vectorizer.transform(all_chunks).toarray().astype("float32")

        # Indexação com FAISS
        index = faiss.IndexFlatL2(VECTOR_SIZE)
        index.add(vectors)

        # Salvar
        faiss.write_index(index, self.index_path)
        with open(self.meta_path, "wb") as f:
            pickle.dump(all_metadatas, f)

        print(f"✅ Indexados {len(all_chunks)} trechos de {len(set(m['source'] for m in all_metadatas))} arquivos.")


class FAISSSearcher:
    def __init__(self, index_path: str, meta_path: str):
        self.index = faiss.read_index(index_path)
        with open(meta_path, "rb") as f:
            self.metadatas = pickle.load(f)

    def search(self, query: str, k: int = 3, max_distance: float = None):
        if not query.strip():
            return []
        if k > self.index.ntotal:
            k = self.index.ntotal

        # Vetorizar consulta
        if USE_MINILM:
            query_vec = model.encode([query], convert_to_numpy=True).astype("float32")
        else:
            query_vec = vectorizer.transform([query]).toarray().astype("float32")

        D, I = self.index.search(query_vec, k)

        results = []
        for i, idx in enumerate(I[0]):
            distance = float(D[0][i])

            # Filtrar por distância máxima se especificado
            if max_distance is not None and distance > max_distance:
                continue

            metadata = self.metadatas[idx]
            results.append({
                "source": metadata["source"],
                "excerpt": metadata["text"][:300] + "..." if len(metadata["text"]) > 300 else metadata["text"],
                "full_text": metadata["text"],
                "distance": distance
            })
        return results