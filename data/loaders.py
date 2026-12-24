import io
import json
from typing import Any
import pandas as pd
import requests
from bs4 import BeautifulSoup
from pypdf import PdfReader


def chunk_text(text: str, chunk_size: int = 700, overlap: int = 100) -> list[str]:
    """Split text into overlapping chunks for ChromaDB indexing."""
    clean = " ".join((text or "").split())
    if not clean:
        return []
    chunks = []
    start = 0
    while start < len(clean):
        end = min(len(clean), start + chunk_size)
        chunks.append(clean[start:end])
        if end >= len(clean):
            break
        start = max(0, end - overlap)
    return chunks


def load_pdf_bytes(file_bytes: bytes, filename: str) -> dict[str, Any]:
    """Extract text from uploaded PDF bytes."""
    reader = PdfReader(io.BytesIO(file_bytes))
    pages_text = []
    for idx, page in enumerate(reader.pages):
        txt = page.extract_text() or ""
        if txt.strip():
            pages_text.append(f"[Page {idx + 1}] {txt.strip()}")
    full_text = "\n".join(pages_text)
    return {
        "source_name": filename,
        "format": "PDF",
        "pages": len(reader.pages),
        "chunks": chunk_text(full_text),
        "preview": full_text[:600],
    }


def load_csv_bytes(file_bytes: bytes, filename: str) -> dict[str, Any]:
    """Load CSV bytes into records + summary chunks."""
    df = pd.read_csv(io.BytesIO(file_bytes))
    summary = (
        f"CSV dataset '{filename}' with {len(df)} rows and columns: {', '.join(df.columns)}. "
        f"Sample rows: {df.head(5).to_dict(orient='records')}"
    )
    return {
        "source_name": filename,
        "format": "CSV",
        "row_count": len(df),
        "columns": list(df.columns),
        "records": df.to_dict(orient="records"),
        "chunks": chunk_text(summary),
        "preview": summary[:600],
    }


def load_json_bytes(file_bytes: bytes, filename: str) -> dict[str, Any]:
    """Load JSON bytes into structured text chunks."""
    obj = json.loads(file_bytes.decode("utf-8"))
    pretty = json.dumps(obj, indent=2)[:8000]
    return {
        "source_name": filename,
        "format": "JSON",
        "data": obj,
        "chunks": chunk_text(pretty),
        "preview": pretty[:600],
    }


def load_webpage_url(url: str, timeout: int = 8) -> dict[str, Any]:
    """Fetch and extract readable text from a selected research webpage."""
    resp = requests.get(url, timeout=timeout, headers={"User-Agent": "TimeMachineEnvIntel/1.0"})
    resp.raise_for_status()
    soup = BeautifulSoup(resp.text, "html.parser")
    for tag in soup(["script", "style", "noscript"]):
        tag.decompose()
    title = (soup.title.string.strip() if soup.title and soup.title.string else url)
    text = " ".join(soup.get_text(separator=" ").split())
    return {
        "source_name": title,
        "source_url": url,
        "format": "Webpage",
        "chunks": chunk_text(text[:15000]),
        "preview": text[:600],
    }
