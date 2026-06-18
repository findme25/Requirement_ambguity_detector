"""
Requirement Ambiguity Detector - Core Analysis Engine
Sprint 1 | US-02

Uses spaCy blank model + PhraseMatcher + regex patterns.
No model download required - works fully offline out of the box.
"""

import re
import spacy
from spacy.matcher import PhraseMatcher
from textblob import TextBlob
from dataclasses import dataclass, field
from typing import List

VAGUE_QUANTIFIERS = [
    "some", "few", "several", "many", "appropriate", "sufficient",
    "adequate", "reasonable", "acceptable", "proper", "suitable",
    "minimal", "various", "numerous",
]

VAGUE_PERFORMANCE = [
    "fast", "quick", "quickly", "slow", "slowly", "efficient",
    "efficiently", "real-time", "realtime", "smooth", "smoothly",
    "responsive", "scalable", "reliable", "robust",
    "high-performance", "low-latency", "near-instant",
]

VAGUE_TEMPORAL = [
    "soon", "eventually", "timely", "regularly", "frequently",
    "periodically", "immediately", "instantly", "promptly",
    "occasionally", "sometimes", "often", "rarely",
]

INCOMPLETE_CONDITIONALS = [
    "if needed", "if necessary", "if required", "when needed",
    "when necessary", "when required", "as needed", "as required",
    "as appropriate", "where applicable", "where necessary",
]

WEAK_MODALS = ["should", "could", "might", "may", "would"]

ACCEPTANCE_KEYWORDS = [
     "Acceptance Criteria:", "given", "when then", "so that",
    "in order to", "verified by", "tested by", "scenario",
]

_nlp = None
_matchers: dict = {}


def _get_nlp():
    global _nlp, _matchers
    if _nlp is not None:
        return _nlp, _matchers
    try:
        _nlp = spacy.load("en_core_web_sm")
    except OSError:
        _nlp = spacy.blank("en")
        _nlp.add_pipe("sentencizer")

    def _build(label, terms):
        m = PhraseMatcher(_nlp.vocab, attr="LOWER")
        m.add(label, [_nlp.make_doc(t) for t in terms])
        return m

    _matchers = {
        "QUANTIFIER": _build("QUANTIFIER", VAGUE_QUANTIFIERS),
        "PERFORMANCE": _build("PERFORMANCE", VAGUE_PERFORMANCE),
        "TEMPORAL":    _build("TEMPORAL",    VAGUE_TEMPORAL),
        "WEAK_MODAL":  _build("WEAK_MODAL",  WEAK_MODALS),
    }
    return _nlp, _matchers


def load_model():
    return _get_nlp()[0]


@dataclass
class Ambiguity:
    phrase: str
    category: str
    severity: str
    explanation: str
    suggestion: str
    start: int = 0
    end: int = 0


@dataclass
class AnalysisResult:
    original: str
    ambiguities: List[Ambiguity] = field(default_factory=list)
    clarification_questions: List[str] = field(default_factory=list)
    rewritten: str = ""
    subjectivity_score: float = 0.0
    overall_severity: str = "Low"


def _detect_vague_words(doc, matchers):
    found = []
    seen = set()

    def add(span, category, severity, explanation, suggestion):
        key = (span.text.lower(), category)
        if key in seen:
            return
        seen.add(key)
        found.append(Ambiguity(span.text, category, severity, explanation, suggestion,
                               span.start_char, span.end_char))

    for _, s, e in matchers["QUANTIFIER"](doc):
        sp = doc[s:e]
        add(sp, "Vague quantifier", "High",
            f'"{sp.text}" does not specify an exact amount or threshold.',
            f'Replace "{sp.text}" with a concrete number or measurable criterion.')

    for _, s, e in matchers["PERFORMANCE"](doc):
        sp = doc[s:e]
        add(sp, "Unmeasured performance term", "High",
            f'"{sp.text}" has no measurable definition.',
            'Specify a metric, e.g. "response time < 2 seconds under 1000 concurrent users".')

    for _, s, e in matchers["TEMPORAL"](doc):
        sp = doc[s:e]
        add(sp, "Vague time reference", "Medium",
            f'"{sp.text}" does not define a specific timeframe.',
            f'Replace "{sp.text}" with a specific window, e.g. "within 24 hours".')

    return found


def _extract_sentence(text, pos):
    start = text.rfind(".", 0, pos)
    start = 0 if start == -1 else start + 1
    end = text.find(".", pos)
    end = len(text) if end == -1 else end + 1
    return text[start:end].strip()


def _detect_passive_voice(text):
    found = []
    pattern = re.compile(
        r'\b(will|shall|should|must|can|may|might|could|is|are|was|were|be)\s+'
        r'(be\s+)?([a-z]+ed|done|sent|shown|given|taken|made|found|used|seen|set|put|known|run)\b',
        re.IGNORECASE
    )
    # Keywords that signal an AC / BDD context — passive is acceptable there
    ac_markers = re.compile(
        r'\b(given|when|then|acceptance criteria|scenario|so that|in order to)\b',
        re.IGNORECASE
    )
    seen = set()
    for m in pattern.finditer(text):
        sentence = _extract_sentence(text, m.start())
        if sentence in seen:
            continue
        # Skip sentences that are part of Given/When/Then blocks
        if ac_markers.search(sentence):
            continue
        seen.add(sentence)
        found.append(Ambiguity(
            phrase=sentence,
            category="Passive voice / missing actor",
            severity="High",
            explanation="Passive voice hides who is responsible for this action.",
            suggestion='Rewrite in active voice: e.g. "The system shall validate..." or "The admin must approve...".',
            start=m.start(),
            end=m.end(),
        ))
    return found


def _detect_weak_modals(doc, matchers):
    found = []
    seen = set()
    for _, s, e in matchers["WEAK_MODAL"](doc):
        sp = doc[s:e]
        word = sp.text.lower()
        if word in seen:
            continue
        seen.add(word)
        found.append(Ambiguity(
            phrase=sp.text,
            category="Weak obligation modal",
            severity="Medium",
            explanation=f'"{sp.text}" implies optionality. Requirements use "must" or "shall".',
            suggestion=f'Replace "{sp.text}" with "must" or "shall" if this is mandatory.',
            start=sp.start_char,
            end=sp.end_char,
        ))
    return found


def _detect_incomplete_conditionals(text):
    found = []
    lower = text.lower()
    for phrase in INCOMPLETE_CONDITIONALS:
        idx = lower.find(phrase)
        if idx != -1:
            found.append(Ambiguity(
                phrase=phrase,
                category="Incomplete conditional",
                severity="Medium",
                explanation=f'"{phrase}" does not define the actual triggering condition.',
                suggestion='Specify exactly when this applies.',
                start=idx,
                end=idx + len(phrase),
            ))
    return found


def _detect_missing_acceptance_criteria(text):
    lower = text.lower()
    has_ac = any(kw in lower for kw in ACCEPTANCE_KEYWORDS)
    if has_ac:
        return []
    return [Ambiguity(
        phrase="(entire requirement)",
        category="Missing acceptance criteria",
        severity="High",
        explanation="No acceptance criteria or verification method found.",
        suggestion='Add "Acceptance Criteria:" with testable Given/When/Then conditions.',
        start=0,
        end=len(text),
    )]


def _generate_rewrite(original, ambiguities):
    notes = []
    seen = set()
    category_notes = {
        "Missing acceptance criteria": "• Add: Acceptance Criteria: [Given ... / When ... / Then ...]",
        "Passive voice / missing actor": "• Rewrite passive sentences naming the actor (system / user / admin).",
    }
    for a in ambiguities:
        if a.category in category_notes:
            note = category_notes[a.category]
        elif a.category == "Vague quantifier":
            note = f'• Replace "{a.phrase}" with a specific number or threshold.'
        elif a.category == "Unmeasured performance term":
            note = f'• Define "{a.phrase}" with a measurable SLA (response time, uptime %).'
        elif a.category == "Vague time reference":
            note = f'• Replace "{a.phrase}" with a specific time window.'
        elif a.category == "Weak obligation modal":
            note = f'• Change "{a.phrase}" to "must" or "shall" if mandatory.'
        elif a.category == "Incomplete conditional":
            note = f'• Expand "{a.phrase}" to a specific testable condition.'
        else:
            continue
        if note not in seen:
            notes.append(note)
            seen.add(note)

    if not notes:
        return original + "\n\n[No changes required - requirement appears clear.]"
    return original + "\n\n--- Suggested improvements ---\n" + "\n".join(notes)


def _generate_questions(ambiguities):
    questions = []
    seen_cats = set()
    cat_questions = {
        "Vague quantifier":            lambda a: f'What is the exact quantity or threshold for "{a.phrase}"?',
        "Unmeasured performance term": lambda a: f'How is "{a.phrase}" measured? What is the acceptable threshold (ms, %, TPS)?',
        "Vague time reference":        lambda a: f'What specific time window does "{a.phrase}" refer to?',
        "Passive voice / missing actor": lambda _: "Who is responsible for this action - the system, the user, or a specific role?",
        "Weak obligation modal":       lambda _: "Is this requirement mandatory (must) or optional (may)?",
        "Incomplete conditional":      lambda a: f'Under exactly what conditions does "{a.phrase}" apply?',
        "Missing acceptance criteria": lambda _: "How will this requirement be verified? What does done look like?",
    }
    for a in ambiguities:
        if a.category in seen_cats:
            continue
        seen_cats.add(a.category)
        fn = cat_questions.get(a.category)
        if fn:
            questions.append(fn(a))
    return questions


def _compute_severity(ambiguities):
    if any(a.severity == "High" for a in ambiguities):
        return "High"
    if any(a.severity == "Medium" for a in ambiguities):
        return "Medium"
    return "Low"


def analyze(text: str) -> AnalysisResult:
    """
    Main entry point. Accepts a requirement/user story string.
    Returns AnalysisResult with ambiguities, questions, and a rewrite guide.
    """
    text = text.strip()
    if not text:
        return AnalysisResult(original=text, rewritten="[No input provided.]")

    nlp, matchers = _get_nlp()
    doc = nlp(text)
    blob = TextBlob(text)

    ambiguities = []
    ambiguities += _detect_vague_words(doc, matchers)
    ambiguities += _detect_passive_voice(text)
    ambiguities += _detect_weak_modals(doc, matchers)
    ambiguities += _detect_incomplete_conditionals(text)
    ambiguities += _detect_missing_acceptance_criteria(text)

    order = {"High": 0, "Medium": 1, "Low": 2}
    ambiguities.sort(key=lambda a: order.get(a.severity, 3))

    return AnalysisResult(
        original=text,
        ambiguities=ambiguities,
        clarification_questions=_generate_questions(ambiguities),
        rewritten=_generate_rewrite(text, ambiguities),
        subjectivity_score=round(float(blob.sentiment.subjectivity), 2),
        overall_severity=_compute_severity(ambiguities),
    )
