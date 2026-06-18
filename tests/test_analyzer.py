"""
Unit tests for analyzer.py  |  Sprint 1 - US-03
Run: pytest tests/ -v --tb=short
"""

import pytest
from src.analyzer import (
    analyze, load_model,
    _detect_vague_words, _detect_passive_voice, _detect_weak_modals,
    _detect_incomplete_conditionals, _detect_missing_acceptance_criteria,
    _generate_questions, _compute_severity,
    _get_nlp, AnalysisResult, Ambiguity,
)

@pytest.fixture(scope="session")
def nlp_and_matchers():
    return _get_nlp()

def make_doc(nlp_and_matchers, text):
    nlp, _ = nlp_and_matchers
    return nlp(text)

# ── analyze() contract ────────────────────────────────────────────────────────

class TestAnalyzeContract:
    def test_returns_analysis_result(self):
        assert isinstance(analyze("The system must allow users to log in."), AnalysisResult)

    def test_empty_string_no_crash(self):
        r = analyze("")
        assert r.original == "" and r.ambiguities == []

    def test_has_all_fields(self):
        r = analyze("The system shall respond quickly.")
        for f in ("ambiguities", "clarification_questions", "rewritten",
                  "subjectivity_score", "overall_severity"):
            assert hasattr(r, f)

    def test_severity_is_valid(self):
        r = analyze("Data should be validated.")
        assert r.overall_severity in ("High", "Medium", "Low")

# ── Vague quantifiers ─────────────────────────────────────────────────────────

class TestVagueQuantifiers:
    def test_detects_some(self, nlp_and_matchers):
        nlp, matchers = nlp_and_matchers
        results = _detect_vague_words(nlp("The system should handle some concurrent users."), matchers)
        assert "some" in [a.phrase.lower() for a in results]

    def test_no_false_positive_on_number(self, nlp_and_matchers):
        nlp, matchers = nlp_and_matchers
        results = _detect_vague_words(nlp("The system must support 100 concurrent users."), matchers)
        assert results == []

    def test_severity_high(self, nlp_and_matchers):
        nlp, matchers = nlp_and_matchers
        results = _detect_vague_words(nlp("Several users must be supported."), matchers)
        hits = [a for a in results if a.category == "Vague quantifier"]
        assert all(a.severity == "High" for a in hits)

# ── Performance terms ─────────────────────────────────────────────────────────

class TestPerformanceTerms:
    def test_detects_fast(self, nlp_and_matchers):
        nlp, matchers = nlp_and_matchers
        results = _detect_vague_words(nlp("The API must respond fast."), matchers)
        assert "fast" in [a.phrase.lower() for a in results]

# ── Passive voice ─────────────────────────────────────────────────────────────

class TestPassiveVoice:
    def test_detects_passive(self):
        results = _detect_passive_voice("The form data will be validated before submission.")
        assert len(results) >= 1

    def test_active_not_flagged(self):
        results = _detect_passive_voice("The system shall validate the form before submission.")
        assert results == []

    def test_severity_high(self):
        results = _detect_passive_voice("Errors should be logged.")
        assert all(a.severity == "High" for a in results)

# ── Weak modals ───────────────────────────────────────────────────────────────

class TestWeakModals:
    def test_detects_should(self, nlp_and_matchers):
        nlp, matchers = nlp_and_matchers
        results = _detect_weak_modals(nlp("The system should send a confirmation email."), matchers)
        assert "should" in [a.phrase.lower() for a in results]

    def test_must_not_flagged(self, nlp_and_matchers):
        nlp, matchers = nlp_and_matchers
        results = _detect_weak_modals(nlp("The system must validate all inputs."), matchers)
        assert results == []

    def test_severity_medium(self, nlp_and_matchers):
        nlp, matchers = nlp_and_matchers
        results = _detect_weak_modals(nlp("The system should log all errors."), matchers)
        assert all(a.severity == "Medium" for a in results)

# ── Incomplete conditionals ───────────────────────────────────────────────────

class TestIncompleteConditionals:
    def test_detects_if_needed(self):
        results = _detect_incomplete_conditionals("The system retries if needed.")
        assert any("if needed" in a.phrase for a in results)

# ── Missing acceptance criteria ───────────────────────────────────────────────

class TestAcceptanceCriteria:
    def test_flags_when_no_ac(self):
        results = _detect_missing_acceptance_criteria(
            "The user should be able to reset their password.")
        assert len(results) == 1 and results[0].severity == "High"

    def test_no_flag_when_given_when_then(self):
        results = _detect_missing_acceptance_criteria(
            "Given the user is logged in, when they click logout, then the session ends.")
        assert results == []

# ── Question generation ───────────────────────────────────────────────────────

class TestQuestionGeneration:
    def test_returns_list(self):
        qs = _generate_questions([Ambiguity("some", "Vague quantifier", "High", "", "")])
        assert isinstance(qs, list) and len(qs) >= 1

    def test_no_duplicate_categories(self):
        amb = [
            Ambiguity("some", "Vague quantifier", "High", "", ""),
            Ambiguity("few",  "Vague quantifier", "High", "", ""),
        ]
        assert len(_generate_questions(amb)) == 1

# ── Severity computation ──────────────────────────────────────────────────────

class TestSeverityComputation:
    def test_high_when_any_high(self):
        amb = [
            Ambiguity("x", "Vague quantifier", "High", "", ""),
            Ambiguity("y", "Weak obligation modal", "Medium", "", ""),
        ]
        assert _compute_severity(amb) == "High"

    def test_medium_when_no_high(self):
        assert _compute_severity([Ambiguity("y", "Modal", "Medium", "", "")]) == "Medium"

# ── Integration ───────────────────────────────────────────────────────────────

class TestIntegration:
    def test_badly_written_requirement(self):
        r = analyze(
            "The system should load quickly and handle some concurrent users. "
            "Data will be validated as needed.")
        assert len(r.ambiguities) >= 3
        assert len(r.clarification_questions) >= 2
        assert r.overall_severity == "High"

    def test_clean_requirement_no_high_issues(self):
        r = analyze(
            "The system must respond to login requests within 2 seconds under 500 "
            "concurrent users. Acceptance Criteria: Given a valid username and password, "
            "when the user submits the form, then the dashboard loads within 2 seconds.")
        high_issues = [a for a in r.ambiguities if a.severity == "High"]
        assert len(high_issues) == 0
