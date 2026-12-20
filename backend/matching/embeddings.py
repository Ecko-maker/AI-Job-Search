# backend/matching/embeddings.py
# ─────────────────────────────────────────────────────────────
# Embedding providers. The model name and key are passed in by the
# caller (from config.settings) — nothing here reads env or hard-codes
# a model.
#
#   Gemini (settings.EMBEDDING_MODEL)   when GEMINI_API_KEY is set
#   lexical TF-IDF (scoring.lexical_embed) otherwise — offline fallback
# ─────────────────────────────────────────────────────────────

from __future__ import annotations

from typing import Callable

from .scoring import lexical_embed

Embedder = Callable[[list[str]], list[list[float]]]

LEXICAL_NAME = "lexical-tfidf"
_GEMINI_BATCH = 100  # batchEmbedContents limit per request


def gemini_embedder(api_key: str, model: str) -> Embedder:
    def embed(texts: list[str]) -> list[list[float]]:
        import google.generativeai as genai  # lazy: only needed when configured

        genai.configure(api_key=api_key)
        name = model if model.startswith("models/") else f"models/{model}"
        vectors: list[list[float]] = []
        for start in range(0, len(texts), _GEMINI_BATCH):
            chunk = texts[start:start + _GEMINI_BATCH]
            result = genai.embed_content(model=name, content=chunk, task_type="semantic_similarity")
            vectors.extend(result["embedding"])
        if len(vectors) != len(texts):
            raise RuntimeError(f"embedding count mismatch: got {len(vectors)} for {len(texts)} texts")
        return vectors

    return embed


def make_embedder(gemini_api_key: str, embedding_model: str) -> tuple[Embedder, str]:
    """Returns (embed_fn, embedder_name). Name is recorded on every MatchResult."""
    if gemini_api_key and embedding_model:
        return gemini_embedder(gemini_api_key, embedding_model), f"gemini:{embedding_model}"
    return lexical_embed, LEXICAL_NAME
