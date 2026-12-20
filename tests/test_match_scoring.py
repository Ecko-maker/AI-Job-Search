"""Match scoring (embeddings + LLM rerank): backend/matching/."""

import pytest

from backend.matching.pipeline import rank_jobs
from backend.matching.scoring import (
    METHOD_EMBEDDING_ONLY,
    METHOD_NOT_RERANKED,
    METHOD_RERANKED,
    combine,
    cosine_similarity,
    lexical_embed,
    parse_rerank_response,
    similarity_score,
)


def test_cosine_similarity():
    assert cosine_similarity([1, 0], [1, 0]) == pytest.approx(1.0)
    assert cosine_similarity([1, 0], [0, 1]) == pytest.approx(0.0)
    assert cosine_similarity([0, 0], [1, 1]) == 0.0
    with pytest.raises(ValueError):
        cosine_similarity([1], [1, 2])


def test_lexical_embed_ranks_overlap_higher():
    vecs = lexical_embed(["python api engineer", "python api backend", "watercolor painting"])
    assert cosine_similarity(vecs[0], vecs[1]) > cosine_similarity(vecs[0], vecs[2])


class TestParseRerank:
    IDS = ["J1", "J2", "J3"]

    def test_valid_entries_are_kept_and_clamped(self):
        out = parse_rerank_response({"results": [
            {"id": "J1", "score": 150, "reason": "Strong fit", "matched_skills": ["Python", 3, ""]},
            {"id": "J2", "score": 41.6, "reason": "Partial"},
        ]}, self.IDS)
        assert out["J1"]["score"] == 100 and out["J1"]["matched_skills"] == ["Python"]
        assert out["J2"]["score"] == 42

    @pytest.mark.parametrize("item", [
        {"id": "J9", "score": 50, "reason": "unknown id"},
        {"id": "J1", "score": True, "reason": "bool is not a score"},
        {"id": "J1", "score": "80", "reason": "string score"},
        {"id": "J1", "score": 80, "reason": "   "},
        {"id": "J1", "score": 80},
    ])
    def test_invalid_entries_are_dropped(self, item):
        assert parse_rerank_response({"results": [item]}, self.IDS) == {}

    def test_first_entry_wins_for_duplicate_ids(self):
        out = parse_rerank_response([{"id": "J1", "score": 10, "reason": "a"}, {"id": "J1", "score": 90, "reason": "b"}], self.IDS)
        assert out["J1"]["score"] == 10

    def test_json_string_with_fence(self):
        raw = '```json\n{"results": [{"id": "J2", "score": 70, "reason": "ok"}]}\n```'
        assert parse_rerank_response(raw, self.IDS)["J2"]["score"] == 70

    def test_garbage(self):
        assert parse_rerank_response("no json here", self.IDS) == {}


class TestCombine:
    JOBS = [{"id": "a"}, {"id": "b"}, {"id": "c"}]
    RANKED = [(1, 0.9), (0, 0.5), (2, 0.1)]  # b most similar, then a, then c

    def test_reranked_jobs_ordered_by_llm_score_and_rest_unscored(self):
        rerank = {1: dict(score=40, reason="meh", matched_skills=[], missing_skills=[]),
                  0: dict(score=85, reason="great", matched_skills=["x"], missing_skills=[])}
        out = combine(self.JOBS, self.RANKED, top_k=2, rerank=rerank, embedder="test")
        assert [(r.job_id, r.match_score, r.method) for r in out] == [
            ("a", 85, METHOD_RERANKED), ("b", 40, METHOD_RERANKED), ("c", None, METHOD_NOT_RERANKED)]
        assert out[0].reason == "great" and "outside the top 2" in out[2].reason

    def test_every_result_has_a_reason(self):
        out = combine(self.JOBS, self.RANKED, top_k=3, rerank={}, embedder="test", rerank_error="TimeoutError")
        assert all(r.reason for r in out)
        assert all(r.method == METHOD_EMBEDDING_ONLY for r in out)
        assert "TimeoutError" in out[0].reason and out[0].match_score == similarity_score(0.9)

    def test_job_index_maps_back(self):
        out = combine(self.JOBS, self.RANKED, top_k=1, rerank={}, embedder="test")
        assert all(self.JOBS[r.job_index]["id"] == r.job_id for r in out)


class TestRankJobs:
    RESUME = "Python backend engineer building REST APIs"
    JOBS = [{"id": "py", "title": "Python Backend Engineer", "description": "REST APIs in Python"},
            {"id": "art", "title": "Illustrator", "description": "Watercolor and ink"}]

    def test_rerank_failure_degrades_to_embedding_only(self):
        def broken(prompt, system):
            raise TimeoutError

        out = rank_jobs(self.RESUME, self.JOBS, embed=lexical_embed, embedder_name="lexical-tfidf",
                        rerank_call=broken, top_k=2)
        assert out[0].job_id == "py" and out[0].method == METHOD_EMBEDDING_ONLY
        assert "TimeoutError" in out[0].reason

    def test_embedding_failure_falls_back_to_lexical_and_says_so(self):
        def no_network(texts):
            raise ConnectionError

        out = rank_jobs(self.RESUME, self.JOBS, embed=no_network, embedder_name="gemini:x", rerank_call=None, top_k=1)
        assert out[0].embedder.startswith("lexical-tfidf (fallback: gemini:x failed with ConnectionError)")

    def test_llm_sees_positional_labels_not_raw_ids(self):
        seen = {}

        def llm(prompt, system):
            seen["prompt"] = prompt
            return {"results": [{"id": "J1", "score": 77, "reason": "fits"}]}

        out = rank_jobs(self.RESUME, self.JOBS, embed=lexical_embed, embedder_name="t", rerank_call=llm, top_k=1)
        assert '<job id="J1">' in seen["prompt"] and 'id="py"' not in seen["prompt"]
        assert (out[0].job_id, out[0].match_score) == ("py", 77)

    def test_no_jobs(self):
        assert rank_jobs(self.RESUME, [], embed=lexical_embed, embedder_name="t", rerank_call=None) == []
