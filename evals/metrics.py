# evals/metrics.py
# ─────────────────────────────────────────────────────────────
# Ranking metrics. Pure functions over a ranked list of graded labels
# (0 = irrelevant … 3 = strong fit), so they're easy to test and reuse.
# ─────────────────────────────────────────────────────────────

from __future__ import annotations

import math
from statistics import mean


def dcg_at_k(labels: list[float], k: int) -> float:
    """Discounted cumulative gain with exponential gain (2^rel - 1)."""
    if k <= 0:
        raise ValueError("k must be positive")
    return sum((2 ** rel - 1) / math.log2(i + 2) for i, rel in enumerate(labels[:k]))


def ndcg_at_k(ranked_labels: list[float], k: int, all_labels: list[float] | None = None) -> float:
    """DCG@k of the ranking divided by the best possible DCG@k.

    all_labels: every label for this query (defaults to ranked_labels) — the
    ideal ranking is built from these, so a system that never surfaces a
    relevant item is penalised even if it ranks only part of the pool.
    Returns 0.0 when no item is relevant (no ideal gain to normalise by).
    """
    pool = ranked_labels if all_labels is None else all_labels
    ideal = dcg_at_k(sorted(pool, reverse=True), k)
    return dcg_at_k(ranked_labels, k) / ideal if ideal > 0 else 0.0


def precision_at_k(ranked_labels: list[float], k: int, threshold: float = 2) -> float:
    """Share of the top k items whose label is >= threshold (k counts missing slots as misses)."""
    if k <= 0:
        raise ValueError("k must be positive")
    return sum(1 for rel in ranked_labels[:k] if rel >= threshold) / k


def summarize(per_query: list[dict], keys: tuple[str, ...]) -> dict:
    """Mean of each metric across queries."""
    return {k: round(mean(q[k] for q in per_query), 4) if per_query else 0.0 for k in keys}
