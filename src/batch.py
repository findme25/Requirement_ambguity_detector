"""
Advanced Batch Analysis Engine
Sprint 4 | Final NLP PhraseMatcher Upgrade
"""

import spacy
from spacy.matcher import PhraseMatcher
import re
import uuid

# Load spaCy model for POS tagging and lemmatization
try:
    nlp = spacy.load("en_core_web_sm")
except OSError:
    nlp = spacy.blank("en")
    nlp.add_pipe("sentencizer")

# Initialize PhraseMatcher
matcher = PhraseMatcher(nlp.vocab, attr="LOWER")

# Expanded Enterprise Dictionaries
VAGUE_WORDS = [
    "some", "few", "several", "many", "appropriate", "sufficient", 
    "adequate", "reasonable", "acceptable", "proper", "suitable", 
    "minimal", "various", "numerous", "quickly", "slowly", 
    "significantly", "substantially", "efficiently"
]

TEMPORAL_WORDS = [
    "soon", "eventually", "timely", "regularly", "frequently", 
    "periodically", "immediately", "instantly", "promptly", 
    "occasionally", "sometimes", "often", "rarely", "real time"
]

SEMANTIC_PHRASES = [
    "user-friendly", "efficient", "seamless", "easy", "intuitive", 
    "robust", "flexible", "customizable", "dynamic", "optimal",
    "suspicious behavior", "unusual activity", "appropriate action", 
    "business priority", "critical task"
]

AI_WORDS = [
    "smart", "intelligent", "intelligently", "ai-driven", 
    "automated", "machine learning", "cognitive", "predictive"
]

NON_FUNCTIONAL_WORDS = [
    "secure", "security", "fast", "scalable", "high-performance", "high performance",
    "low-latency", "reliable", "responsive"
]

WEAK_PHRASES = ["should", "could", "might", "may", "would"]

CONDITIONAL_WORDS = [
    "if needed", "if necessary", "as required", "when appropriate", 
    "where applicable", "when necessary", "whenever possible", "if required"
]

# Add patterns to PhraseMatcher
def _add_patterns(name, phrases):
    patterns = [nlp.make_doc(text) for text in phrases]
    matcher.add(name, patterns)

_add_patterns("LEXICAL", VAGUE_WORDS)
_add_patterns("TEMPORAL", TEMPORAL_WORDS)
_add_patterns("SEMANTIC", SEMANTIC_PHRASES)
_add_patterns("AI", AI_WORDS)
_add_patterns("NON_FUNCTIONAL", NON_FUNCTIONAL_WORDS)
_add_patterns("WEAK", WEAK_PHRASES)
_add_patterns("CONDITIONAL", CONDITIONAL_WORDS)

def advanced_analyze_requirement(req_data: dict) -> dict:
    req_id = req_data.get("id", "")
    text = req_data.get("text", "")
    
    if not req_id:
        req_id = f"REQ-{str(uuid.uuid4())[:6].upper()}"
        
    doc = nlp(text)
    
    score = 0
    types = set()
    terms = []
    explanations = []
    
    # 1. Execute PhraseMatcher
    matches = matcher(doc)
    
    # Collect unique matches
    matched_spans = []
    for match_id, start, end in matches:
        span = doc[start:end]
        matched_spans.append((nlp.vocab.strings[match_id], span.text.lower()))

    # Deduplicate while preserving order
    unique_matches = list(dict.fromkeys(matched_spans))

    for category, phrase in unique_matches:
        if phrase not in terms:
            terms.append(phrase)
            
        if category == "LEXICAL":
            types.add("Lexical")
            score += 10
            explanations.append(f"The term '{phrase}' is a vague modifier. Provide an exact measurable threshold.")
        elif category == "TEMPORAL":
            types.add("Temporal")
            score += 15
            explanations.append(f"The term '{phrase}' is temporally ambiguous. Specify an exact timeframe.")
        elif category == "SEMANTIC":
            types.add("Semantic")
            score += 20
            explanations.append(f"The phrase '{phrase}' lacks a clear, testable definition. Define exact criteria.")
        elif category == "AI":
            types.add("Scope (AI)")
            score += 25
            explanations.append(f"The term '{phrase}' is too broad. Specify the exact algorithm, ruleset, or logic.")
        elif category == "NON_FUNCTIONAL":
            types.add("Non-functional")
            score += 20
            explanations.append(f"The term '{phrase}' is non-functional without a measurable SLA. Provide specific metrics.")
        elif category == "WEAK":
            types.add("Weak Language")
            score += 10
            explanations.append(f"The modal '{phrase}' implies optionality. Use 'must' or 'shall' if mandatory.")
        elif category == "CONDITIONAL":
            types.add("Conditional")
            score += 15
            explanations.append(f"The phrase '{phrase}' hides the actual triggering condition. State the condition explicitly.")

    # 2. Composite Penalties (Aggressive Scoring)
    if "Lexical" in types and "Weak Language" in types:
        score += 15
        explanations.append("Combined penalty (+15): Weak obligation combined with vague terms.")
        
    if "Semantic" in types and "Non-functional" in types:
        score += 20
        explanations.append("Combined penalty (+20): Non-functional requirement with undefined semantic meaning.")

    if score > 100:
        score = 100

    # Risk Classification
    if score <= 20:
        risk = "Low"
    elif score <= 45:
        risk = "Medium"
    elif score <= 70:
        risk = "High"
    else:
        risk = "Critical"

    # Confidence Scoring
    confidence = 95 if score == 0 else min(100, 75 + (len(terms) * 6))
    if len(types) > 1:
        confidence = min(100, confidence + 5)

    # Generated Rewrite
    suggested_rewrite = text
    if score > 0:
        # Replace longest phrases first to prevent partial word replacements breaking longer phrases
        for phrase in sorted(terms, key=len, reverse=True):
            replacement = f"[{phrase.upper()}_SLA_REQUIRED]"
            
            # Smart Semantic/Security Rewrite Replacements
            if phrase in ["secure", "security", "high security"]:
                replacement = "enforce AES-256 encryption and multi-factor authentication"
            elif phrase in ["fast", "quickly", "immediately", "high performance", "high-performance", "real time"]:
                replacement = "within 500ms under load"
            elif phrase in ["scalable"]:
                replacement = "support up to 10,000 concurrent users without degradation"
            elif phrase in ["suspicious behavior", "unusual activity"]:
                replacement = "flag transactions exceeding $10,000 or originating from blacklisted IPs"
            elif phrase in ["efficient", "efficiently", "optimal"]:
                replacement = "using less than 500MB RAM"
            elif phrase in WEAK_PHRASES:
                replacement = "shall"
            elif phrase in CONDITIONAL_WORDS:
                replacement = "when [EXACT_CONDITION_MET]"
            elif phrase in ["appropriate action"]:
                replacement = "execute [SPECIFIC_ERROR_HANDLING_ROUTINE]"
            
            # Case insensitive regex replace mapping word boundaries
            suggested_rewrite = re.sub(r'\b' + re.escape(phrase) + r'\b', replacement, suggested_rewrite, flags=re.IGNORECASE)

    return {
        "Requirement ID": req_id,
        "Requirement": text,
        "Ambiguity Detected": "Yes" if score > 0 else "No",
        "Ambiguity Types": ", ".join(types) if types else "None",
        "Ambiguous Terms": ", ".join(terms) if terms else "None",
        "Severity Score": score,
        "Risk Level": risk,
        "Explanation": " ".join(explanations) if explanations else "Requirement is clear and measurable.",
        "Suggested Rewrite": suggested_rewrite,
        "Confidence %": f"{confidence}%"
    }

def analyze_batch(inputs: list) -> list[dict]:
    """
    Takes a list of dictionaries [{'id': '..', 'text': '..'}], applies advanced NLP batch analysis,
    and returns a summary list of dictionaries suitable for CSV export.
    Ignores empty strings.
    """
    results = []
    for item in inputs:
        if isinstance(item, str):
            item = {"id": "", "text": item}
            
        text = item.get("text", "").strip()
        if not text:
            continue
            
        results.append(advanced_analyze_requirement(item))
    return results
