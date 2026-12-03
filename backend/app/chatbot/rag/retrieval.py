"""TF-IDF cosine retrieval over markdown knowledge-base files (local only)."""
import json
import re
from pathlib import Path

from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.metrics.pairwise import cosine_similarity

KB_DIR = Path(__file__).resolve().parent.parent / "knowledge_base"
STORE_DIR = Path(__file__).resolve().parent / "store"

_store = None


def _load_chunks() -> list[dict]:
    chunks = []
    for md in sorted(KB_DIR.glob("*.md")):
        text = md.read_text(encoding="utf-8")
        for block in re.split(r"\n(?=## )", text):
            block = block.strip()
            if len(block) < 40:
                continue
            heading = block.splitlines()[0].lstrip("# ").strip()
            chunks.append({"doc": md.name, "heading": heading, "text": block})
    return chunks


def build_index() -> dict:
    chunks = _load_chunks()
    if not chunks:
        return {"chunks": [], "matrix": None}
    vectorizer = TfidfVectorizer(stop_words="english", max_features=8000)
    matrix = vectorizer.fit_transform([c["text"] for c in chunks])
    STORE_DIR.mkdir(parents=True, exist_ok=True)
    (STORE_DIR / "index.json").write_text(
        json.dumps({"chunks": chunks}, ensure_ascii=False), encoding="utf-8"
    )
    return {"chunks": chunks, "matrix": matrix, "vectorizer": vectorizer}


def get_index() -> dict:
    global _store
    if _store is None or _store.get("matrix") is None:
        _store = build_index()
    return _store


def retrieve(query: str, k: int = 4) -> list[dict]:
    idx = get_index()
    if idx["matrix"] is None or not idx["chunks"]:
        return []
    q = idx["vectorizer"].transform([query])
    scores = cosine_similarity(q, idx["matrix"]).ravel()
    order = scores.argsort()[::-1][:k]
    return [
        {
            "doc": idx["chunks"][i]["doc"],
            "heading": idx["chunks"][i]["heading"],
            "text": idx["chunks"][i]["text"][:800],
            "score": round(float(scores[i]), 3),
        }
        for i in order
        if scores[i] > 0.05
    ]
