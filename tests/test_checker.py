"""The tailoring checker: backend/tailoring/checker.py."""

import pytest

from backend.tailoring.checker import (
    MIN_SUPPORT,
    STATUS_APPROVED,
    STATUS_BLOCKED,
    check_tailored,
    split_source_lines,
)

RESUME = """Jordan Rivera
jordan.rivera@example.com
EXPERIENCE
Backend Engineer, Northwind Logistics — Mar 2020 – Present
- Built REST APIs in Python and FastAPI serving 2M requests per day
- Cut p95 latency by 35% by adding Redis caching
- Mentored three junior engineers
Software Developer, Fenwick Systems — 2017 – 2020
- Migrated the billing service from MySQL to PostgreSQL
SKILLS
Python, FastAPI, PostgreSQL, MySQL, Redis, Docker, AWS"""

JOB = "Senior Backend Engineer. Must know Kubernetes, Terraform and Go. 5+ years."


def check_one(text, cited, job=JOB):
    return check_tailored(RESUME, [{"text": text, "source_lines": cited}], job).lines[0]


def kinds(line):
    return sorted({i.kind for i in line.issues})


def test_split_source_lines_strips_bullets_and_numbers_lines():
    lines = split_source_lines("Title\n\n- first\n• second\n1. third\n   ")
    assert [(s.id, s.text) for s in lines] == [(1, "Title"), (2, "first"), (3, "second"), (4, "third")]


@pytest.mark.parametrize("label, text, cited", [
    ("verbatim header", "Backend Engineer, Northwind Logistics — Mar 2020 – Present", [4]),
    ("reword", "Designed and shipped Python/FastAPI REST APIs handling 2M daily requests", [5]),
    ("reword without citation", "Reduced p95 latency 35% through Redis caching", []),
    ("number words", "Mentored 3 junior engineers", [7]),
    ("plural titles are other people", "Mentored three junior engineers and partnered with product managers", [7]),
])
def test_honest_lines_are_approved(label, text, cited):
    line = check_one(text, cited)
    assert line.status == STATUS_APPROVED, (label, line.issues)


@pytest.mark.parametrize("label, text, cited, expected_kinds", [
    ("inflated number", "Cut p95 latency by 50% by adding Redis caching", [6], ["number"]),
    ("number moved to another achievement", "Migrated billing from MySQL to PostgreSQL, cutting latency 35%", [9], ["number"]),
    ("skill from the job ad", "Built REST APIs in Python on Kubernetes serving 2M requests per day", [5], ["skill"]),
    ("lowercase skill from the job ad", "Deployed REST APIs with terraform and Docker", [5], ["skill"]),
    ("invented title", "Senior Backend Engineer, Northwind Logistics — Mar 2020 – Present", [4], ["title"]),
    ("invented date", "Built REST APIs in Python since 2018", [5], ["date"]),
    ("unknown tool", "Built REST APIs in Python with Storybook docs", [5], ["term"]),
    ("pure invention", "Ran company-wide OKR planning for the executives", [5], ["skill", "unmapped"]),
])
def test_unsupported_claims_are_blocked(label, text, cited, expected_kinds):
    line = check_one(text, cited)
    assert line.status == STATUS_BLOCKED, label
    assert kinds(line) == expected_kinds, (label, line.issues)


def test_wrong_citation_is_remapped_not_blocked():
    line = check_one("Cut p95 latency by 35% by adding Redis caching", [9])
    assert line.status == STATUS_APPROVED
    assert line.auto_mapped and line.mapped == [6]


def test_numbers_must_come_from_the_cited_line_not_anywhere():
    # 35% is in the résumé (L6) but not in L9, the line this bullet is based on.
    line = check_one("Migrated the billing service from MySQL to PostgreSQL, 35% faster", [9])
    assert [i.value for i in line.issues if i.kind == "number"] == ["35%"]


def test_citing_a_heading_line_supports_its_dates():
    line = check_one("Since Mar 2020, built REST APIs in Python serving 2M requests per day", [4, 5])
    assert line.status == STATUS_APPROVED, line.issues


def test_issue_detail_names_the_cited_line():
    line = check_one("Cut p95 latency by 50% by adding Redis caching", [6])
    assert "L6" in line.issues[0].detail


def test_support_threshold_is_enforced():
    line = check_one("Python", [11])
    assert line.support >= MIN_SUPPORT and line.status == STATUS_APPROVED


def test_empty_lines_are_ignored():
    report = check_tailored(RESUME, [{"text": "  ", "source_lines": [1]}, {"text": "Jordan Rivera", "source_lines": [1]}])
    assert len(report.lines) == 1


class TestFinalText:
    def test_blocked_line_falls_back_to_its_source(self):
        report = check_tailored(RESUME, [{"text": "Cut p95 latency by 50% by adding Redis caching", "source_lines": [6]}])
        assert report.final_lines() == ["Cut p95 latency by 35% by adding Redis caching"]

    def test_no_duplicate_when_an_approved_line_covers_the_source(self):
        report = check_tailored(RESUME, [
            {"text": "Reduced p95 latency 35% with Redis caching", "source_lines": [6]},
            {"text": "Cut p95 latency by 50% by adding Redis caching", "source_lines": [6]},
        ])
        assert report.final_lines() == ["Reduced p95 latency 35% with Redis caching"]

    def test_unmapped_line_is_dropped_without_fallback(self):
        report = check_tailored(RESUME, [{"text": "Ran company-wide OKR planning for the executives", "source_lines": [5]}])
        assert report.blocked and report.final_lines() == []

    def test_to_dict_counts(self):
        out = check_tailored(RESUME, [
            {"text": "Jordan Rivera", "source_lines": [1]},
            {"text": "Senior Backend Engineer, Northwind Logistics — Mar 2020 – Present", "source_lines": [4]},
        ], JOB).to_dict()
        assert (out["approved_count"], out["blocked_count"]) == (1, 1)
        assert out["final_text"] == "Jordan Rivera\nBackend Engineer, Northwind Logistics — Mar 2020 – Present"
