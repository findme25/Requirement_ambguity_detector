# 🔍 Requirement Ambiguity Detector

> **Fresher Hackathon — Assessment Challenge**
> A practical NLP tool that analyses requirements, user stories, and acceptance criteria for ambiguity — built with spaCy, TextBlob, and Streamlit. No API key needed. Fully offline.

---

## 📦 Setup

```bash
# 1. Clone / unzip the project
cd requirement_ambiguity_detector

# 2. Create a virtual environment (recommended)
python -m venv venv
source venv/bin/activate        # Windows: venv\Scripts\activate

# 3. Install dependencies
pip install -r requirements.txt
```

---

## 🚀 Run

```bash
streamlit run src/app.py
```

Opens at **http://localhost:8501** in your browser.

---

## 🧪 Run Tests

```bash
pytest tests/ -v
```

**78 unit tests** across 4 test files, 0 failures.

```text
tests/test_analyzer.py      — 23 tests  (core NLP engine)
tests/test_ui_helpers.py    — 15 tests  (highlight, questions, rewrite)
tests/test_sprint3.py       — 26 tests  (score, clipboard, edge cases)
tests/test_sprint4.py       — 14 tests  (demo samples, report builder, batch analysis)
```

---

## 🧠 What It Detects

| Category | Severity | Example phrase |
|---|---|---|
| Vague quantifier | 🔴 High | "some", "several", "appropriate" |
| Unmeasured performance term | 🔴 High | "fast", "real-time", "smooth" |
| Passive voice / missing actor | 🔴 High | "data will be validated" |
| Missing acceptance criteria | 🔴 High | No Given/When/Then found |
| Weak obligation modal | 🟡 Medium | "should", "could", "might" |
| Vague time reference | 🟡 Medium | "soon", "eventually", "regularly" |
| Incomplete conditional | 🟡 Medium | "if needed", "as required" |

---

## 🖥 Features

- **Highlighted input** — ambiguous phrases colour-coded by severity inline in the original text
- **Clarity Score (0–100)** — deducts points per issue (High=−20, Medium=−10, Low=−5)
- **Ambiguity cards** — each issue shows category, explanation, and a fix suggestion
- **Clarification questions** — stakeholder-ready questions generated per category
- **Rewrite guide** — improvement checklist based on detected issues
- **Copy to clipboard** — one-click copy of the rewrite guide
- **Export full report** — downloadable `.txt` report with all findings
- **Batch CSV Analysis** — robust engine with advanced POS tagging to process huge lists of requirements instantly and assign additive severity risk scores
- **3 pre-loaded demo samples** — instantly load and analyze High / Medium / Low risk examples from the sidebar

---

## 🏗 Project Structure

```
requirement_ambiguity_detector/
├── src/
│   ├── analyzer.py     ← NLP engine (spaCy PhraseMatcher + regex + TextBlob)
│   ├── batch.py        ← Batch CSV processing logic
│   ├── samples.py      ← 3 pre-loaded demo requirements
│   └── app.py          ← Streamlit UI
├── tests/
│   ├── test_analyzer.py
│   ├── test_ui_helpers.py
│   ├── test_sprint3.py
│   └── test_sprint4.py
├── requirements.txt
└── README.md
```

---

## ⚙️ Tech Stack

| Library | Purpose |
|---|---|
| `spaCy` (blank model) | PhraseMatcher for vague term detection in single analysis |
| `spaCy` (`en_core_web_sm`) | Advanced `PhraseMatcher` logic for multi-word semantic ambiguity detection in the Batch Engine |
| `TextBlob` | Subjectivity scoring per sentence |
| `re` (stdlib) | Passive voice and conditional pattern detection |
| `Streamlit` | Web UI |
| `pytest` | Unit testing (142 tests) |

> **Single vs Batch Mode:** Single-analysis uses a fast blank model to run entirely offline with minimal overhead. The new **Batch Engine** utilizes `spaCy`'s `PhraseMatcher` alongside expanded enterprise dictionaries to detect multi-word semantic ambiguities (e.g. "suspicious behavior", "high performance"). It applies strict additive composite scoring and generates smart, domain-specific rewrites.

---

## 📐 Assumptions

- Input is English text only
- Passive voice detection uses regex — covers the most common auxiliary + past-participle patterns
- Given/When/Then sentences are excluded from passive voice detection (BDD context)
- Rewrite output is a guided improvement checklist, not a fully auto-generated sentence

## ⚠️ Known Limitations

- Does not understand domain-specific jargon (e.g. "SLA" is not flagged as vague)
- Passive voice regex may miss complex nested multi-clause constructions
- Subjectivity score (TextBlob) is sentence-level and may vary for short inputs
- No support for non-English requirements

## 🔮 Possible Enhancements (Next Steps)

- Integrate `en_core_web_sm` for deeper dependency-parse-based passive voice detection
- Add support for JIRA / Confluence import via API
- PDF/Word export of the full report
- Browser extension to analyse requirements in Jira or Confluence in-place
- Fine-tuned ML classifier trained on labelled requirement datasets

---

## 🧩 Agile Development Summary

| Sprint | Focus | Stories | Tests added |
|---|---|---|---|
| Sprint 1 | Core NLP engine | US-01 to US-03 | 23 |
| Sprint 2 | Streamlit UI | US-04 to US-07 | +15 (38 total) |
| Sprint 3 | Score, clipboard, edge cases | US-08 to US-10 | +26 (64 total) |
| Sprint 4 | Demo samples, report, batch  | US-11 to US-13 | +14 (78 total) |

---

*Built with ❤️ for the Fresher Hackathon · Powered by spaCy · TextBlob · Streamlit*
