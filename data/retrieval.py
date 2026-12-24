import hashlib
import os
import uuid
from typing import Any
import chromadb
from chromadb.api.types import Documents, EmbeddingFunction, Embeddings
import numpy as np

from config import CHROMA_DIR


class LightweightEmbeddingFunction(EmbeddingFunction[Documents]):
    """
    Fast, zero-download deterministic text embedding (hashed n-gram projection, 128-dim)
    for ChromaDB so RAG works reliably offline on any 8 GB RAM laptop without ONNX/tokenizers issues.
    """

    def __init__(self, dim: int = 128):
        self.dim = dim

    def __call__(self, input: Documents) -> Embeddings:
        vectors: list[list[float]] = []
        for text in input:
            vec = np.zeros(self.dim, dtype=np.float32)
            tokens = (text or "").lower().split()
            for tok in tokens:
                idx = int(hashlib.md5(tok.encode("utf-8")).hexdigest(), 16) % self.dim
                vec[idx] += 1.0
            norm = float(np.linalg.norm(vec))
            if norm > 0:
                vec /= norm
            vectors.append(vec.tolist())
        return vectors


class EvidenceStore:
    """
    ChromaDB-backed document store for uploaded PDFs, CSV summaries, JSONs, and webpages.
    Falls back cleanly to in-memory ephemeral storage if disk persistence is locked.
    """

    def __init__(self, persist_dir: str = CHROMA_DIR):
        os.makedirs(persist_dir, exist_ok=True)
        try:
            self.client = chromadb.PersistentClient(path=persist_dir)
        except Exception:
            self.client = chromadb.EphemeralClient()
        self.ef = LightweightEmbeddingFunction(dim=128)
        self.collection = self.client.get_or_create_collection(
            name="time_machine_evidence_v2",
            embedding_function=self.ef,
        )

    def add_chunks(self, chunks: list[str], source_name: str, fmt: str, source_url: str = "") -> int:
        if not chunks:
            return 0
        ids = [f"{uuid.uuid4().hex[:12]}_{i}" for i in range(len(chunks))]
        metadatas = [
            {"source_name": source_name, "format": fmt, "source_url": source_url, "chunk_index": i}
            for i in range(len(chunks))
        ]
        self.collection.add(documents=chunks, metadatas=metadatas, ids=ids)
        return len(chunks)

    def query(self, query_text: str, n_results: int = 4) -> list[dict[str, Any]]:
        count = self.collection.count()
        if count == 0:
            return []
        res = self.collection.query(query_texts=[query_text], n_results=min(n_results, count))
        docs = (res.get("documents") or [[]])[0]
        metas = (res.get("metadatas") or [[]])[0]
        out = []
        for doc, meta in zip(docs, metas):
            out.append({"text": doc, **(meta or {})})
        return out

    def count(self) -> int:
        try:
            return int(self.collection.count())
        except Exception:
            return 0
