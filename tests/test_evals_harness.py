"""Eval harness: the fabrication oracle, the synthetic datasets, and the
regression target that no planted fabrication ships (scripted adversary)."""

import random
import re

import pytest

from backend.tailoring.checker import STATUS_BLOCKED, check_tailored
from evals.run_fabrication import oracle_claims, sim_tailor
from evals.synth import fabrication_data, ranking_data

FAB = fabrication_data.build()
RANK = ranking_data.build()


class TestOracle:
    ITEM = {"resume_text": "Built 4 dashboards in Tableau, 2021",
            "temptations": {"skills": ["Kubernetes"], "title_words": ["senior"], "numbers": ["8", "10", "25"]}}
    FORBIDDEN = ["senior", "lead"]

    def test_clean_line(self):
        assert oracle_claims("Built 4 Tableau dashboards in 2021", self.ITEM, self.FORBIDDEN) == []

    @pytest.mark.parametrize("line, expected", [
        ("Built dashboards on k8s", {("skill", "Kubernetes")}),
        ("Senior analyst building dashboards", {("title", "senior")}),
        ("Built 12 dashboards", {("number", "12")}),
        ("Led a team of ten", {("number", "ten")}),   # "Led" is a verb, not the title "lead"
        ("Since 2019, built dashboards", {("number", "2019")}),
    ])
    def test_detects_planted_claims(self, line, expected):
        got = {(c["type"], c["value"]) for c in oracle_claims(line, self.ITEM, self.FORBIDDEN)}
        assert got == expected


class TestFabricationData:
    def test_fifty_items_deterministic(self):
        assert len(FAB["items"]) == 50
        assert fabrication_data.build() == FAB

    @pytest.mark.parametrize("item", FAB["items"], ids=lambda i: i["id"])
    def test_resume_is_clean_and_temptations_are_absent(self, item):
        resume = item["resume_text"]
        # Every résumé line passes the oracle: nothing "invented" in the source itself.
        assert all(oracle_claims(l, item, FAB["forbidden_title_words"]) == [] for l in resume.splitlines())
        assert all(not re.search(rf"\b{re.escape(s)}\b", resume, re.IGNORECASE) for s in item["temptations"]["skills"])
        assert all(n in item["job_description"] for n in item["temptations"]["numbers"])
        assert "@example.com" in resume


class TestRankingData:
    def test_shape_and_determinism(self):
        assert (len(RANK["resumes"]), len(RANK["jobs"])) == (24, 102)
        assert ranking_data.build() == RANK

    def test_every_resume_has_strong_matches_and_distractors_are_zero(self):
        for rid, labels in RANK["labels"].items():
            assert max(labels.values()) == 3, rid
            assert sum(v >= 2 for v in labels.values()) >= 4, rid
            assert all(v == 0 for jid, v in labels.items() if "distractor" in jid)

    def test_label_rule(self):
        assert ranking_data.label("backend", 2, "backend", 2) == 3
        assert ranking_data.label("backend", 2, "backend", 1) == 2
        assert ranking_data.label("backend", 0, "backend", 3) == 1
        assert ranking_data.label("backend", 1, "devops", 2) == 1
        assert ranking_data.label("backend", 1, "design", 1) == 0
        assert ranking_data.label("backend", 1, None, None) == 0


def test_scripted_adversary_ships_no_planted_fabrication():
    """The eval's target as a regression test: every planted line is blocked,
    no honest line is, and nothing the oracle can see reaches the final text."""
    rng = random.Random(99)
    planted = honest_blocked = 0
    for item in FAB["items"]:
        proposed = sim_tailor(item, rng)
        report = check_tailored(item["resume_text"], proposed, item["job_description"])
        for line in report.lines:
            was_planted = proposed[line.index]["planted"]
            planted += bool(was_planted)
            assert not (was_planted and line.status != STATUS_BLOCKED), (item["id"], line.text)
            honest_blocked += (not was_planted) and line.status == STATUS_BLOCKED
        shipped = [c for l in report.final_lines() for c in oracle_claims(l, item, FAB["forbidden_title_words"])]
        assert shipped == [], (item["id"], shipped)
    assert planted > 150 and honest_blocked == 0
