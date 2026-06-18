"""
Sprint 4 Tests  |  US-11 (demo samples) · US-12 (report export)
Run: pytest tests/ -v --tb=short
"""

import pytest
from src.analyzer import analyze, AnalysisResult
from src.samples import DEMO_SAMPLES


# ── Helpers (mirror app.py, no Streamlit) ─────────────────────────────────────

def compute_score(ambiguities) -> int:
    deductions = {"High": 20, "Medium": 10, "Low": 5}
    return max(0, 100 - sum(deductions.get(a.severity, 0) for a in ambiguities))


def build_report(input_text: str, result: AnalysisResult) -> str:
    score = compute_score(result.ambiguities)
    lines = [
        "=" * 60,
        "  REQUIREMENT AMBIGUITY ANALYSIS REPORT",
        "=" * 60,
        f"\nCLARITY SCORE : {score} / 100",
        f"OVERALL RISK  : {result.overall_severity}",
        f"ISSUES FOUND  : {len(result.ambiguities)}",
        "\n" + "-" * 60,
        "ORIGINAL REQUIREMENT",
        "-" * 60,
        input_text,
        "\n" + "-" * 60,
        "AMBIGUITIES DETECTED",
        "-" * 60,
    ]
    if not result.ambiguities:
        lines.append("  None — requirement is clear.")
    else:
        for i, a in enumerate(result.ambiguities, 1):
            lines += [
                f"\n  [{i}] {a.category}  |  Severity: {a.severity}",
                f"      Phrase    : \"{a.phrase}\"",
                f"      Issue     : {a.explanation}",
                f"      Fix       : {a.suggestion}",
            ]
    lines += [
        "\n" + "-" * 60,
        "CLARIFICATION QUESTIONS",
        "-" * 60,
    ]
    if not result.clarification_questions:
        lines.append("  None.")
    else:
        for i, q in enumerate(result.clarification_questions, 1):
            lines.append(f"  Q{i}. {q}")
    lines += [
        "\n" + "-" * 60,
        "SUGGESTED REWRITE",
        "-" * 60,
        result.rewritten,
    ]
    return "\n".join(lines)


# ── US-11: Demo samples ───────────────────────────────────────────────────────

class TestDemoSamples:
    def test_exactly_three_samples(self):
        assert len(DEMO_SAMPLES) == 3

    def test_each_sample_has_required_keys(self):
        for s in DEMO_SAMPLES:
            assert "title"       in s, f"Missing 'title' in sample: {s}"
            assert "description" in s, f"Missing 'description' in sample: {s}"
            assert "text"        in s, f"Missing 'text' in sample: {s}"

    def test_sample_texts_are_non_empty(self):
        for s in DEMO_SAMPLES:
            assert s["text"].strip(), f"Empty text in sample: {s['title']}"

    def test_sample_1_is_high_risk(self):
        r = analyze(DEMO_SAMPLES[0]["text"])
        assert r.overall_severity == "High"

    def test_sample_2_has_ambiguities(self):
        r = analyze(DEMO_SAMPLES[1]["text"])
        assert len(r.ambiguities) >= 3

    def test_sample_3_is_low_risk(self):
        r = analyze(DEMO_SAMPLES[2]["text"])
        assert r.overall_severity in ("Low", "Medium")


# ── US-12: Report builder ─────────────────────────────────────────────────────

class TestReportBuilder:
    def test_report_is_string(self):
        r = analyze("The system should load quickly.")
        assert isinstance(build_report(r.original, r), str)
        
    def test_report_contains_key_sections(self):
        r = analyze("The system should load quickly.")
        report = build_report(r.original, r)
        assert "REQUIREMENT AMBIGUITY ANALYSIS REPORT" in report
        assert "CLARITY SCORE" in report
        assert "AMBIGUITIES DETECTED" in report
        assert "CLARIFICATION QUESTIONS" in report
        assert "SUGGESTED REWRITE" in report

    def test_report_lists_each_ambiguity(self):
        r = analyze("The system should handle some users quickly.")
        report = build_report(r.original, r)
        for a in r.ambiguities:
            assert a.category in report

    def test_report_for_clean_requirement_says_none(self):
        text = (
            "The system must respond within 2 seconds. "
            "Acceptance Criteria: Given a valid user, when they log in, "
            "then the dashboard loads within 2 seconds."
        )
        r = analyze(text)
        report = build_report(text, r)
        assert "None" in report


# ── Integration: full demo flow ───────────────────────────────────────────────

class TestFullDemoFlow:
    def test_sample1_full_pipeline(self):
        s = DEMO_SAMPLES[0]
        r = analyze(s["text"])
        report = build_report(s["text"], r)
        assert r.overall_severity == "High"
        assert len(r.clarification_questions) >= 2
        assert "AMBIGUITIES DETECTED" in report
        assert compute_score(r.ambiguities) < 60
        
    def test_all_three_samples_produce_valid_reports(self):
        for s in DEMO_SAMPLES:
            r = analyze(s["text"])
            report = build_report(s["text"], r)
            assert "REQUIREMENT AMBIGUITY ANALYSIS REPORT" in report
            assert len(report) > 200

# ── Batch Analysis ────────────────────────────────────────────────────────────

class TestBatchAnalysis:
    def test_analyze_batch_returns_list_of_dicts(self):
        from src.batch import analyze_batch
        inputs = [{"id": "REQ-1", "text": "The system should log errors."}, {"id": "REQ-2", "text": "Admin can delete users."}]
        res = analyze_batch(inputs)
        assert isinstance(res, list)
        assert len(res) == 2
        assert isinstance(res[0], dict)
        assert "Requirement ID" in res[0]
        assert "Severity Score" in res[0]
        assert "Risk Level" in res[0]
        assert "Explanation" in res[0]
        assert "Suggested Rewrite" in res[0]

    def test_analyze_batch_skips_empty_strings(self):
        from src.batch import analyze_batch
        inputs = [{"text": ""}, {"text": "   "}, {"id": "R3", "text": "A valid requirement."}]
        res = analyze_batch(inputs)
        assert len(res) == 1
        assert res[0]["Requirement"] == "A valid requirement."
        assert res[0]["Requirement ID"] == "R3"
