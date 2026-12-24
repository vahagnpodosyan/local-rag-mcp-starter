"""Shared embedding + Qdrant helpers (used by ingest.py and server.py)."""
import os

import httpx
from qdrant_client import QdrantClient

OLLAMA_URL = os.getenv("OLLAMA_URL", "http://ollama:11434").rstrip("/")
QDRANT_URL = os.getenv("QDRANT_URL", "http://qdrant:6333")
EMBED_MODEL = os.getenv("EMBED_MODEL", "nomic-embed-text")
COLLECTION = os.getenv("COLLECTION", "knowledge")


def qdrant() -> QdrantClient:
    return QdrantClient(url=QDRANT_URL)


def embed(texts: list[str]) -> list[list[float]]:
    resp = httpx.post(
        f"{OLLAMA_URL}/api/embed",
        json={"model": EMBED_MODEL, "input": texts},
        timeout=120,
    )
    resp.raise_for_status()
    return resp.json()["embeddings"]
