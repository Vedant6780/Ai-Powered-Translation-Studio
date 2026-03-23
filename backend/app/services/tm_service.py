"""Translation Memory service — FAISS-based vector storage and retrieval."""

import os
import json
import numpy as np
import faiss
from typing import Optional, Dict, List
from app.config import settings
from app.services.embedding_service import generate_embedding, generate_embeddings_batch

# In-memory stores (per project)
_indices: Dict[int, faiss.IndexFlatIP] = {}
_metadata: Dict[int, List[Dict]] = {}

DIMENSION = 384  # all-MiniLM-L6-v2 output dimension


def _get_index_path(project_id: int) -> str:
    return os.path.join(settings.FAISS_INDEX_DIR, f"project_{project_id}.index")


def _get_meta_path(project_id: int) -> str:
    return os.path.join(settings.FAISS_INDEX_DIR, f"project_{project_id}_meta.json")


def _load_index(project_id: int):
    """Load or create a FAISS index for a project."""
    if project_id in _indices:
        return

    index_path = _get_index_path(project_id)
    meta_path = _get_meta_path(project_id)

    os.makedirs(settings.FAISS_INDEX_DIR, exist_ok=True)

    if os.path.exists(index_path):
        _indices[project_id] = faiss.read_index(index_path)
        with open(meta_path, "r", encoding="utf-8") as f:
            _metadata[project_id] = json.load(f)
    else:
        _indices[project_id] = faiss.IndexFlatIP(DIMENSION)  # Inner product (cosine for normalized vectors)
        _metadata[project_id] = []


def _save_index(project_id: int):
    """Persist a FAISS index and metadata to disk."""
    os.makedirs(settings.FAISS_INDEX_DIR, exist_ok=True)
    faiss.write_index(_indices[project_id], _get_index_path(project_id))
    with open(_get_meta_path(project_id), "w", encoding="utf-8") as f:
        json.dump(_metadata[project_id], f, ensure_ascii=False, indent=2)


def add_to_tm(source_text: str, target_text: str, project_id: int, extra_meta: dict = None):
    """Add an approved source-target pair to Translation Memory."""
    _load_index(project_id)

    embedding = generate_embedding(source_text)
    vector = np.array([embedding], dtype=np.float32)

    _indices[project_id].add(vector)
    _metadata[project_id].append({
        "source_text": source_text,
        "target_text": target_text,
        **(extra_meta or {}),
    })

    _save_index(project_id)


def search_tm(source_text: str, project_id: int, top_k: int = 1) -> Optional[Dict]:
    """Search Translation Memory for the best match. Returns {'target_text': ..., 'score': ...} or None."""
    _load_index(project_id)

    if _indices[project_id].ntotal == 0:
        return None

    embedding = generate_embedding(source_text)
    vector = np.array([embedding], dtype=np.float32)

    scores, ids = _indices[project_id].search(vector, min(top_k, _indices[project_id].ntotal))

    if len(ids[0]) == 0 or ids[0][0] == -1:
        return None

    best_idx = int(ids[0][0])
    best_score = float(scores[0][0])

    if best_idx < len(_metadata[project_id]):
        meta = _metadata[project_id][best_idx]
        return {
            "source_text": meta["source_text"],
            "target_text": meta["target_text"],
            "score": best_score,
        }

    return None


def search_tm_multiple(source_text: str, project_id: int, top_k: int = 5) -> List[Dict]:
    """Search TM and return top-k matches."""
    _load_index(project_id)

    if _indices[project_id].ntotal == 0:
        return []

    embedding = generate_embedding(source_text)
    vector = np.array([embedding], dtype=np.float32)

    k = min(top_k, _indices[project_id].ntotal)
    scores, ids = _indices[project_id].search(vector, k)

    results = []
    for i in range(len(ids[0])):
        idx = int(ids[0][i])
        score = float(scores[0][i])
        if idx != -1 and idx < len(_metadata[project_id]):
            meta = _metadata[project_id][idx]
            results.append({
                "source_text": meta["source_text"],
                "target_text": meta["target_text"],
                "score": score,
            })

    return results


def search_tm_batch(source_texts: List[str], project_id: int, top_k: int = 1) -> List[Optional[Dict]]:
    """Search TM for a batch of texts using optimized batch embeddings."""
    _load_index(project_id)

    if _indices[project_id].ntotal == 0:
        return [None] * len(source_texts)

    embeddings = generate_embeddings_batch(source_texts)
    vectors = np.array(embeddings, dtype=np.float32)

    k = min(top_k, _indices[project_id].ntotal)
    scores, ids = _indices[project_id].search(vectors, k)

    results = []
    for i in range(len(source_texts)):
        best_idx = int(ids[i][0])
        best_score = float(scores[i][0])

        if best_idx != -1 and best_idx < len(_metadata[project_id]):
            meta = _metadata[project_id][best_idx]
            results.append({
                "source_text": meta["source_text"],
                "target_text": meta["target_text"],
                "score": best_score,
            })
        else:
            results.append(None)

    return results
