"""Chunk markdown docs, embed them with Ollama and (re)index into Qdrant."""
import os
import pathlib
import time
import uuid

from qdrant_client.models import Distance, PointStruct, VectorParams

from rag import COLLECTION, embed, qdrant

DOCS_DIR = pathlib.Path(__file__).parent / "docs"
CHUNK_SIZE = 1200
CHUNK_OVERLAP = 150
MAX_WAIT_SECONDS = int(os.getenv("INGEST_WAIT_SECONDS", "300"))


def chunk_text(text: str, size: int = CHUNK_SIZE, overlap: int = CHUNK_OVERLAP) -> list[str]:
    paragraphs = [p.strip() for p in text.split("\n\n") if p.strip()]
    chunks: list[str] = []
    current = ""
    for para in paragraphs:
        if current and len(current) + len(para) + 2 > size:
            chunks.append(current)
            current = current[-overlap:] + "\n\n" + para
        else:
            current = f"{current}\n\n{para}" if current else para
    if current.strip():
        chunks.append(current.strip())
    return chunks


def wait_for_embedder() -> bool:
    deadline = time.time() + MAX_WAIT_SECONDS
    while time.time() < deadline:
        try:
            embed(["ping"])
            return True
        except Exception as exc:  # model still pulling / ollama not up yet
            print(f"[ingest] waiting for embedding model: {exc}", flush=True)
            time.sleep(5)
    return False


def main() -> None:
    files = sorted(DOCS_DIR.glob("**/*.md"))
    if not files:
        print("[ingest] no markdown files in docs/, skipping", flush=True)
        return

    texts: list[str] = []
    payloads: list[dict] = []
    for path in files:
        source = path.relative_to(DOCS_DIR).as_posix()
        for i, chunk in enumerate(chunk_text(path.read_text(encoding="utf-8"))):
            texts.append(chunk)
            payloads.append({"source": source, "chunk": i, "text": chunk})

    if not wait_for_embedder():
        print("[ingest] embedding model unavailable, skipping indexing", flush=True)
        return

    client = qdrant()
    dim = len(embed(["dimension probe"])[0])
    if client.collection_exists(COLLECTION):
        client.delete_collection(COLLECTION)
    client.create_collection(
        COLLECTION,
        vectors_config=VectorParams(size=dim, distance=Distance.COSINE),
    )

    points: list[PointStruct] = []
    for batch_start in range(0, len(texts), 16):
        end = batch_start + 16
        vectors = embed(texts[batch_start:end])
        for idx, (vec, payload) in enumerate(zip(vectors, payloads[batch_start:end]), start=batch_start):
            point_id = str(uuid.uuid5(uuid.NAMESPACE_URL, f"{payload['source']}#{idx}"))
            points.append(PointStruct(id=point_id, vector=vec, payload=payload))

    client.upsert(collection_name=COLLECTION, points=points)
    print(f"[ingest] indexed {len(points)} chunks from {len(files)} files into '{COLLECTION}'", flush=True)


if __name__ == "__main__":
    main()
