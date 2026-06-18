"""
Sprint 3 Tests  |  US-10
Edge cases, severity score, colour mapping, clipboard safety, empty-state handling.
Run: pytest tests/ -v --tb=short
"""

import pytest
from src.analyzer import analyze, Ambiguity, _compute_severity


# ── Helpers (mirroring app.py logic, no Streamlit import) ────────────────────

def compute_score(ambiguities) -> int:
    deductions = {"High": 20, "Medium": 10, "Low": 5}
    total = sum(deductions.get(a.severity, 0) for a in ambiguities)
    return max(0, 100 - total)


def score_colour(score: int) -> str:
    if score >= 75:
        return "#10b981"
    if score >= 45:
        return "#f59e0b"
    return "#ef4444"


def score_label(score: int) -> str:
    if score >= 75:
        return "🟢 Clear"
    if score >= 45:
        return "🟡 Needs Work"
    return "🔴 High Risk"


def severity_css_class(severity: str) -> str:
    mapping = {"High": "badge-high", "Medium": "badge-medium", "Low": "badge-low"}
    return mapping.get(severity, "badge-low")


def clipboard_safe(text: str) -> str:
    """Mirrors the JS-safe escaping in app.py's _copy_button."""
    return text.replace("`", "'").replace("\\", "\\\\").replace("\n", "\\n")


# ── US-08: Clarity score (severity gauge) ────────────────────────────────────

class TestClarityScore:
    def test_perfect_score_when_no_ambiguities(self):
        assert compute_score([]) == 100

    def test_multiple_issues_accumulate(self):
        amb = [
            Ambiguity("a", "Vague quantifier", "High", "", ""),
            Ambiguity("b", "Vague quantifier", "High", "", ""),
            Ambiguity("c", "Weak obligation modal", "Medium", "", ""),
        ]
        assert compute_score(amb) == 100 - 20 - 20 - 10  # 50

    def test_score_never_below_zero(self):
        amb = [Ambiguity(str(i), "Vague quantifier", "High", "", "") for i in range(10)]
        assert compute_score(amb) == 0

    def test_real_bad_requirement_scores_low(self):
        r = analyze(
            "The system should load quickly and handle some concurrent users. "
            "Data will be validated as needed."
        )
        assert compute_score(r.ambiguities) < 50


# ── Colour & label mapping (US-08) ───────────────────────────────────────────

class TestScoreColourAndLabel:
    @pytest.mark.parametrize("score,colour", [
        (100, "#10b981"),
        (75,  "#10b981"),
        (45,  "#f59e0b"),
        (0,   "#ef4444"),
    ])
    def test_colour_thresholds(self, score, colour):
        assert score_colour(score) == colour

    @pytest.mark.parametrize("score,label", [
        (100, "🟢 Clear"),
        (75,  "🟢 Clear"),
        (45,  "🟡 Needs Work"),
        (0,   "🔴 High Risk"),
    ])
    def test_label_thresholds(self, score, label):
        assert score_label(score) == label


# ── Severity CSS class mapping (US-08) ───────────────────────────────────────

class TestSeverityCSSMapping:
    def test_unknown_severity_falls_back(self):
        assert severity_css_class("Unknown") == "badge-low"

    def test_empty_string_falls_back(self):
        assert severity_css_class("") == "badge-low"


# ── Clipboard safety (US-09) ─────────────────────────────────────────────────

class TestClipboardSafety:
    def test_backticks_replaced(self):
        result = clipboard_safe("use `this` value")
        assert "`" not in result
        assert "'" in result

    def test_newlines_escaped(self):
        result = clipboard_safe("line one\nline two")
        assert "\\n" in result
        assert "\n" not in result
        
    def test_plain_text_unchanged(self):
        text = "The system must respond within 2 seconds."
        assert clipboard_safe(text) == text

    def test_empty_string_safe(self):
        assert clipboard_safe("") == ""


# ── Edge cases: analyzer robustness ──────────────────────────────────────────

class TestAnalyzerEdgeCases:
    def test_single_word_input(self):
        r = analyze("fast")
        assert isinstance(r.ambiguities, list)
        
    def test_very_long_input(self):
        long = ("The system should handle some users quickly. " * 100).strip()
        r = analyze(long)
        assert r.overall_severity == "High"

    def test_all_caps_input(self):
        r = analyze("THE SYSTEM SHOULD HANDLE SOME USERS QUICKLY.")
        # Should still detect vague terms case-insensitively
        assert len(r.ambiguities) >= 1

    def test_result_is_deterministic(self):
        text = "The system should handle some users quickly."
        r1 = analyze(text)
        r2 = analyze(text)
        assert len(r1.ambiguities) == len(r2.ambiguities)
        
    def test_unicode_input_no_crash(self):
        r = analyze("Le système devrait charger rapidement pour quelques utilisateurs.")
        assert r is not None

    def test_requirement_with_numbers_and_ac_is_fully_clean(self):
        r = analyze(
            "The system must respond in 200ms for 1000 concurrent users. "
            "Acceptance Criteria: Given 1000 users logged in, when a request is made, "
            "then the response arrives within 200ms."
        )
        high_issues = [a for a in r.ambiguities if a.severity == "High"]
        assert len(high_issues) == 0


# ── Empty-state handling ──────────────────────────────────────────────────────

class TestEmptyStateHandling:
    def test_empty_ambiguities_score_100(self):
        assert compute_score([]) == 100

    def test_questions_list_is_always_list(self):
        r = analyze("")
        assert isinstance(r.clarification_questions, list)
