"""Claim extraction used by the tailoring checker: backend/tailoring/claims.py."""

import pytest

from backend.tailoring.claims import (
    content_words,
    extract_dates,
    extract_numbers,
    extract_skills,
    extract_titles,
    mentions,
    new_terms,
    normalize_title,
    stem,
    support,
)


class TestNumbers:
    @pytest.mark.parametrize("text, expected", [
        ("Cut costs 40%", {("pct", 40.0)}),
        ("Cut costs 40 percent", {("pct", 40.0)}),
        ("3x faster builds", {("mult", 3.0)}),
        ("Saved $1.2M", {("num", 1_200_000.0)}),
        ("Saved $1,200,000", {("num", 1_200_000.0)}),
        ("2.5k daily users", {("num", 2_500.0)}),
        ("Mentored five engineers", {("num", 5.0)}),
    ])
    def test_normalizes(self, text, expected):
        assert extract_numbers(text) == expected

    def test_same_value_different_spelling_matches(self):
        assert extract_numbers("$1.2M") == extract_numbers("$1,200,000")

    def test_years_are_dates_not_numbers(self):
        assert extract_numbers("Joined in 2021 and hired 12") == {("num", 12.0)}

    def test_digits_inside_names_are_ignored(self):
        assert extract_numbers("Ran jobs on EC2 and S3") == set()

    def test_percent_and_plain_are_different_claims(self):
        assert ("pct", 35.0) not in extract_numbers("a team of 35")


class TestDates:
    def test_month_year(self):
        assert extract_dates("Mar 2020 – Present") == {"2020", "2020-03"}

    def test_full_month_name(self):
        assert "2019-09" in extract_dates("September 2019")

    def test_quarter(self):
        assert extract_dates("Launched in Q3 2021") == {"2021", "Q3-2021"}

    def test_plain_years(self):
        assert extract_dates("2017 – 2020") == {"2017", "2020"}

    def test_no_dates(self):
        assert extract_dates("Built 3 services") == set()


class TestSkills:
    def test_vocabulary_and_aliases_resolve_to_canonical(self):
        found = extract_skills("Built APIs with Python on k8s")
        assert {"Python", "Kubernetes"} <= set(found)
        assert found["Kubernetes"] == "k8s"

    def test_case_sensitive_words_are_not_skills(self):
        assert "Excel" not in extract_skills("I excel at planning")
        assert "Excel" in extract_skills("Built models in Excel")

    def test_short_alias_does_not_match_inside_words(self):
        # Regression: "TS" (TypeScript) used to match the end of "requests".
        assert "TypeScript" not in extract_skills("handling 2M daily requests")

    def test_tech_looking_tokens(self):
        found = extract_skills("Migrated to ClickHouse and EC2")
        assert "clickhouse" in found and "EC2" in found

    def test_extra_terms_from_job_ad(self):
        assert extract_skills("used pulumi daily", frozenset({"pulumi"})) == {"pulumi": "pulumi"}

    def test_extra_term_not_double_counted(self):
        found = extract_skills("Kubernetes cluster", frozenset({"kubernetes"}))
        assert [k for k in found if k.lower() == "kubernetes"] == ["Kubernetes"]

    def test_mentions_handles_aliases_and_plurals(self):
        assert mentions("ran k8s clusters", "Kubernetes")
        assert mentions("Built REST APIs", "api")
        assert not mentions("Python developer", "Kubernetes")


class TestTitles:
    def test_long_title(self):
        # Regression: three words between seniority and role noun used to slip through.
        assert extract_titles("Senior Associate Machine Learning Engineer, Acme") == {
            "senior associate machine learning engineer"}

    def test_plural_roles_describe_other_people(self):
        assert extract_titles("Mentored three junior engineers") == set()

    def test_role_claimed_in_context(self):
        assert "engineering manager" in extract_titles("Promoted to Engineering Manager")

    def test_executive_titles(self):
        assert "co-founder" in extract_titles("Co-founder of a small studio")

    def test_normalize_title(self):
        assert normalize_title("Sr. Data Engineer") == "senior data engineer"
        assert normalize_title("as a Product Manager") == "product manager"


class TestOverlap:
    def test_content_words_drop_stopwords_numbers_and_rewrite_verbs(self):
        assert content_words("Led the migration of 3 services") == {"migration", stem("services")}

    def test_paraphrase_keeps_full_support(self):
        assert support("Reduced p95 latency 35% through Redis caching",
                       "Cut p95 latency by 35% by adding Redis caching") == pytest.approx(1.0)

    def test_unrelated_line_has_no_support(self):
        assert support("Ran company-wide OKR planning", "Built REST APIs in Python") == 0.0


class TestNewTerms:
    RESUME = "Built dashboards in Tableau. Hit every goal. Worked on systems for March reporting."

    def test_unknown_tool_mid_sentence(self):
        assert new_terms("Built the order service using Storybook", self.RESUME) == ["Storybook"]

    def test_known_term_passes(self):
        assert new_terms("Shipped dashboards in Tableau", self.RESUME) == []

    def test_multiword_run_reported_whole(self):
        assert new_terms("Worked with the Design Systems team", self.RESUME) == ["Design Systems"]

    def test_whole_word_match_only(self):
        # "goal" in the résumé must not make "Go" look known.
        assert new_terms("Wrote services in Go", self.RESUME) == ["Go"]

    def test_clause_start_and_months_ignored(self):
        assert new_terms("Kubernetes rollout", self.RESUME) == []      # first word: documented gap
        assert new_terms("Joined in March 2021", self.RESUME) == []
