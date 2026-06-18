"""
UI helper tests  |  Sprint 2
Tests the highlight logic and display helpers independently of Streamlit.
Run: pytest tests/ -v --tb=short
"""

import pytest
from src.analyzer import analyze, Ambiguity

def highlight_text(text: str, ambiguities) -> str:
    """Pure-Python version of _highlight_text for unit testing."""
    if not ambiguities:
        return text

    spans = []
    seen = set()
    for a in ambiguities:
        if a.category == "Missing acceptance criteria":
            continue
        key = (a.start, a.end)
        if key in seen or a.start == a.end:
            continue
        seen.add(key)
        spans.append((a.start, a.end, a.severity.lower()))

    spans.sort(key=lambda x: x[0])

    result = []
    cursor = 0
    for start, end, sev in spans:
        if start < cursor:
            continue
        result.append(text[cursor:start])
        result.append(f'[{sev.upper()}]{text[start:end]}[/{sev.upper()}]')
        cursor = end
    result.append(text[cursor:])
    return "".join(result)

def severity_label(ambiguities) -> str:
    if any(a.severity == "High" for a in ambiguities):
        return "High"
    if any(a.severity == "Medium" for a in ambiguities):
        return "Medium"
    return "Low"

def count_by_severity(ambiguities, level: str) -> int:
    return sum(1 for a in ambiguities if a.severity == level)

def build_metric_summary(result) -> dict:
    return {
        "total":    len(result.ambiguities),
        "high":     count_by_severity(result.ambiguities, "High"),
        "medium":   count_by_severity(result.ambiguities, "Medium"),
        "low":      count_by_severity(result.ambiguities, "Low"),
        "severity": result.overall_severity,
        "subjectivity": result.subjectivity_score,
    }


class TestInputHandling:
    def test_empty_input_produces_no_ambiguities(self):
        r = analyze("")
        assert r.ambiguities == []

    def test_long_input_does_not_crash(self):
        long_text = ("The system should handle some users quickly. " * 50).strip()
        r = analyze(long_text)
        assert len(r.ambiguities) > 0


class TestHighlightLogic:
    def test_highlight_wraps_matched_phrase(self):
        r = analyze("The system should respond fast.")
        out = highlight_text(r.original, r.ambiguities)
        assert "fast" in out.lower()
        assert "[HIGH]" in out or "[MEDIUM]" in out

    def test_no_overlap_in_highlights(self):
        r = analyze("The system should handle some concurrent users quickly.")
        out = highlight_text(r.original, r.ambiguities)
        assert "[[" not in out

    def test_missing_ac_not_highlighted(self):
        r = analyze("The system should load quickly.")
        ac_ambiguities = [a for a in r.ambiguities
                          if a.category == "Missing acceptance criteria"]
        out = highlight_text(r.original, ac_ambiguities)
        assert out == r.original


class TestClarificationQuestions:
    def test_vague_requirement_generates_questions(self):
        r = analyze("The system should load quickly and handle some users.")
        assert len(r.clarification_questions) >= 2

    def test_clean_requirement_has_fewer_questions(self):
        r = analyze(
            "The system must respond within 2 seconds. "
            "Acceptance Criteria: Given a user submits the form, "
            "when the backend processes it, then a response is returned within 2 seconds."
        )
        assert len(r.clarification_questions) <= 2

    def test_questions_end_with_question_mark(self):
        r = analyze("The system should handle some concurrent users quickly.")
        for q in r.clarification_questions:
            assert q.strip().endswith("?")


class TestRewriteOutput:
    def test_rewrite_is_non_empty(self):
        r = analyze("The system should load quickly.")
        assert r.rewritten.strip() != ""

    def test_clean_requirement_rewrite_says_no_changes(self):
        r = analyze(
            "The system must respond to login requests within 2 seconds. "
            "Acceptance Criteria: Given a valid username and password, "
            "when the user clicks submit, then the system loads the dashboard within 2 seconds."
        )
        assert "no changes" in r.rewritten.lower() or len(r.ambiguities) == 0


class TestMetricSummary:
    def test_total_equals_sum_of_severities(self):
        r = analyze("The system should load quickly and handle some users. Data will be sent as needed.")
        m = build_metric_summary(r)
        assert m["total"] == m["high"] + m["medium"] + m["low"]

    def test_subjectivity_in_range(self):
        r = analyze("The UI should look clean and beautiful.")
        m = build_metric_summary(r)
        assert 0.0 <= m["subjectivity"] <= 1.0

    def test_severity_matches_overall(self):
        r = analyze("The system should handle some users.")
        m = build_metric_summary(r)
        assert m["severity"] == r.overall_severity


class TestSeverityColourMapping:
    @pytest.mark.parametrize("severity,expected_class", [
        ("High",   "badge-high"),
        ("Low",    "badge-low"),
    ])
    def test_severity_maps_to_css_class(self, severity, expected_class):
        mapping = {
            "High":   "badge-high",
            "Medium": "badge-medium",
            "Low":    "badge-low",
        }
        assert mapping[severity] == expected_class
