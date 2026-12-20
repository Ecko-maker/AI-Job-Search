"""LLM output parsing and the tailor → check pipeline: backend/tailoring/pipeline.py."""

import pytest

from backend.tailoring.checker import STATUS_APPROVED, STATUS_BLOCKED
from backend.tailoring.pipeline import (
    TailoringError,
    build_tailor_prompt,
    parse_tailor_response,
    tailor_resume,
)

RESUME = "Ada Ng\nData Analyst, Copperleaf — 2021 – 2024\n- Built weekly Tableau dashboards\n- Automated reporting in SQL"


class TestParse:
    def test_dict_with_lines_and_mixed_id_formats(self):
        raw = {"lines": [{"text": "a", "source_lines": ["L1", 2, "x", " l3 "]}]}
        assert parse_tailor_response(raw) == [{"text": "a", "source_lines": [1, 2, 3]}]

    def test_scalar_citation(self):
        assert parse_tailor_response({"lines": [{"text": "a", "source_lines": "L4"}]})[0]["source_lines"] == [4]

    def test_json_string_in_code_fence(self):
        raw = '```json\n{"lines": [{"text": "a", "source_lines": [1]}]}\n```'
        assert parse_tailor_response(raw) == [{"text": "a", "source_lines": [1]}]

    def test_bullets_key_and_bare_list_accepted(self):
        assert parse_tailor_response({"bullets": [{"text": "a", "source_lines": []}]})[0]["text"] == "a"
        assert parse_tailor_response([{"text": "b", "source_lines": [1]}])[0]["text"] == "b"

    def test_items_without_text_are_dropped(self):
        assert parse_tailor_response({"lines": [{"text": ""}, {"nope": 1}, {"text": "ok"}]}) == [
            {"text": "ok", "source_lines": []}]

    @pytest.mark.parametrize("raw", [
        {"raw_text": "Sure! Here is your résumé:"},   # llm_client's wrapper for non-JSON replies
        {"lines": []},
        {"something": "else"},
        "not json at all",
    ])
    def test_unusable_output_raises(self, raw):
        with pytest.raises(TailoringError):
            parse_tailor_response(raw)


def test_prompt_numbers_every_source_line_and_includes_job():
    prompt = build_tailor_prompt(RESUME, target_role="Analyst", job_text="Needs Looker")
    for i in range(1, 5):
        assert f"[L{i}]" in prompt
    assert "Needs Looker" in prompt and "Target role: Analyst" in prompt


def test_pipeline_runs_checker_on_llm_output():
    seen = {}

    def fake_llm(prompt, system):
        seen["prompt"] = prompt
        return {"lines": [
            {"text": "Ada Ng", "source_lines": [1]},
            {"text": "Built weekly Tableau and Looker dashboards", "source_lines": [3]},
            {"text": "Automated SQL reporting", "source_lines": [4]},
        ]}

    report = tailor_resume(RESUME, fake_llm, job_text="Needs Looker")
    assert "[L3] Built weekly Tableau dashboards" in seen["prompt"]
    assert [l.status for l in report.lines] == [STATUS_APPROVED, STATUS_BLOCKED, STATUS_APPROVED]
    assert report.final_lines() == ["Ada Ng", "Built weekly Tableau dashboards", "Automated SQL reporting"]


def test_empty_resume_is_rejected_before_calling_llm():
    def boom(prompt, system):
        raise AssertionError("LLM should not be called")

    with pytest.raises(ValueError):
        tailor_resume("  \n ", boom)
