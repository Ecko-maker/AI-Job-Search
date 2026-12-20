"""Ranking metrics: evals/metrics.py."""

import math

import pytest

from evals.metrics import dcg_at_k, ndcg_at_k, precision_at_k, summarize

L3 = math.log2(3)  # discount at rank 2


class TestDCG:
    def test_exponential_gain_and_log_discount(self):
        # (2^3-1)/log2(2) + (2^2-1)/log2(3) + 0
        assert dcg_at_k([3, 2, 0], 3) == pytest.approx(7 + 3 / L3)

    def test_cuts_at_k(self):
        assert dcg_at_k([3, 3, 3], 1) == pytest.approx(7)

    def test_k_beyond_list_uses_whole_list(self):
        assert dcg_at_k([1], 10) == pytest.approx(1)

    def test_rejects_non_positive_k(self):
        with pytest.raises(ValueError):
            dcg_at_k([1], 0)


class TestNDCG:
    def test_perfect_ranking_is_one(self):
        assert ndcg_at_k([3, 2, 1, 0], 10) == pytest.approx(1.0)

    def test_reversed_ranking(self):
        expected = (3 / L3 + 7 / 2) / (7 + 3 / L3)
        assert ndcg_at_k([0, 2, 3], 3) == pytest.approx(expected)

    def test_ideal_comes_from_full_pool(self):
        # Only one item ranked, but a better item existed in the pool.
        assert ndcg_at_k([2], 2, all_labels=[3, 2]) == pytest.approx(3 / (7 + 3 / L3))

    def test_relevant_item_missing_from_top_k_scores_zero(self):
        assert ndcg_at_k([0, 0], 2, all_labels=[3, 0, 0]) == 0.0

    def test_no_relevant_items_is_zero_not_nan(self):
        assert ndcg_at_k([0, 0, 0], 3) == 0.0

    def test_bounded(self):
        assert 0.0 <= ndcg_at_k([1, 3, 0, 2], 3) <= 1.0


class TestPrecision:
    def test_threshold_two(self):
        assert precision_at_k([3, 2, 1, 0, 2], 5) == pytest.approx(3 / 5)

    def test_short_list_counts_missing_slots_as_misses(self):
        assert precision_at_k([3], 5) == pytest.approx(1 / 5)

    def test_custom_threshold(self):
        assert precision_at_k([1, 1, 0], 3, threshold=1) == pytest.approx(2 / 3)

    def test_rejects_non_positive_k(self):
        with pytest.raises(ValueError):
            precision_at_k([1], 0)


def test_summarize_means_each_metric():
    per_query = [{"a": 1.0, "b": 0.0}, {"a": 0.5, "b": 1.0}]
    assert summarize(per_query, ("a", "b")) == {"a": 0.75, "b": 0.5}


def test_summarize_empty():
    assert summarize([], ("a",)) == {"a": 0.0}
