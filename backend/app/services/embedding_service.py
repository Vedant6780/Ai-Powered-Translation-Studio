"""Embedding service — generate vector embeddings using sentence-transformers."""

from sentence_transformers import SentenceTransformer
from typing import List
from app.config import settings

# Lazy-loaded model instance
_model = None


def _get_model() -> SentenceTransformer:
    """Load the embedding model (lazy singleton)."""
    global _model
    if _model is None:
        _model = SentenceTransformer(settings.EMBEDDING_MODEL)
    return _model


def generate_embedding(text: str) -> List[float]:
    """Generate a vector embedding for a single text string."""
    model = _get_model()
    embedding = model.encode(text, normalize_embeddings=True)
    return embedding.tolist()


def generate_embeddings_batch(texts: List[str]) -> List[List[float]]:
    """Generate embeddings for a batch of texts (more efficient)."""
    model = _get_model()
    embeddings = model.encode(texts, normalize_embeddings=True, batch_size=32, show_progress_bar=False)
    return [emb.tolist() for emb in embeddings]
