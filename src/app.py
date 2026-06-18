"""
Requirement Ambiguity Detector — Streamlit UI
Sprint 4 | US-11 (demo samples), US-12 (about/docs), final polish
Run: streamlit run src/app.py
"""

import streamlit as st
from analyzer import analyze, AnalysisResult
from samples import DEMO_SAMPLES

# ── Page config ────────────────────────────────────────────────────────────────

st.set_page_config(
    page_title="Requirement Ambiguity Detector",
    page_icon="🔍",
    layout="wide",
    initial_sidebar_state="expanded",
)

# ── CSS ────────────────────────────────────────────────────────────────────────

st.markdown("""
<style>
body { font-family: 'Segoe UI', sans-serif; }

.badge-high   { background:#fee2e2; color:#991b1b; padding:3px 10px; border-radius:20px; font-size:12px; font-weight:600; }
.badge-medium { background:#fef3c7; color:#92400e; padding:3px 10px; border-radius:20px; font-size:12px; font-weight:600; }
.badge-low    { background:#d1fae5; color:#065f46; padding:3px 10px; border-radius:20px; font-size:12px; font-weight:600; }

.amb-card { border-left:4px solid #e5e7eb; padding:12px 16px; margin-bottom:10px; border-radius:0 8px 8px 0; }
.amb-card.high   { border-left-color:#ef4444; background:#fff5f5; }
.amb-card.medium { border-left-color:#f59e0b; background:#fffbeb; }
.amb-card.low    { border-left-color:#10b981; background:#f0fdf4; }
.amb-phrase   { font-weight:700; font-size:14px; color:#111827; }
.amb-category { font-size:12px; color:#6b7280; margin-bottom:4px; }
.amb-explain  { font-size:13px; color:#374151; margin-bottom:4px; }
.amb-suggest  { font-size:13px; color:#1d4ed8; font-style:italic; }

.highlight-high   { background:#fecaca; border-radius:3px; padding:1px 3px; font-weight:600; }
.highlight-medium { background:#fde68a; border-radius:3px; padding:1px 3px; font-weight:600; }
.highlight-low    { background:#a7f3d0; border-radius:3px; padding:1px 3px; font-weight:600; }

.gauge-wrap { background:#f3f4f6; border-radius:12px; padding:16px 20px; margin-bottom:14px; }
.gauge-bar-bg { background:#e5e7eb; border-radius:99px; height:14px; width:100%; }
.gauge-bar    { border-radius:99px; height:14px; }

.sev-banner-high   { background:#fee2e2; border:1px solid #fca5a5; border-radius:8px; padding:10px 16px; color:#7f1d1d; font-weight:600; margin-bottom:10px; }
.sev-banner-medium { background:#fef3c7; border:1px solid #fcd34d; border-radius:8px; padding:10px 16px; color:#78350f; font-weight:600; margin-bottom:10px; }
.sev-banner-low    { background:#d1fae5; border:1px solid #6ee7b7; border-radius:8px; padding:10px 16px; color:#064e3b; font-weight:600; margin-bottom:10px; }

.q-item { display:flex; gap:10px; padding:9px 0; border-bottom:1px solid #e5e7eb; font-size:14px; color:#374151; }
.q-num  { font-weight:700; color:#6366f1; min-width:22px; }

.rewrite-box { background:#f0f9ff; border:1px solid #bae6fd; border-radius:8px; padding:16px;
               font-size:13px; color:#0c4a6e; line-height:1.8; white-space:pre-wrap; font-family:monospace; }

.copy-btn { cursor:pointer; background:#6366f1; color:#fff; border:none; border-radius:6px;
            padding:7px 16px; font-size:13px; font-weight:600; margin-top:10px; }
.copy-btn:hover { background:#4f46e5; }
.copy-ok  { color:#065f46; font-size:13px; margin-top:4px; display:none; }

/* Demo sample card */
.demo-card { border:1px solid #e5e7eb; border-radius:10px; padding:14px 16px; margin-bottom:8px;
             cursor:pointer; transition:box-shadow .15s; background:#fff; }
.demo-card:hover { box-shadow:0 2px 8px rgba(0,0,0,.08); }
.demo-card-title { font-weight:600; font-size:14px; color:#111827; }
.demo-card-desc  { font-size:12px; color:#6b7280; margin-top:2px; }

.divider { border:none; border-top:1px solid #e5e7eb; margin:16px 0; }

/* About section */
.about-box { background:#f8fafc; border:1px solid #e2e8f0; border-radius:10px; padding:18px 20px; font-size:13px; line-height:1.8; color:#374151; }
.about-box h4 { margin:0 0 8px; color:#111827; }
.about-box code { background:#e5e7eb; padding:1px 5px; border-radius:4px; font-size:12px; }
</style>
""", unsafe_allow_html=True)


# ── Helpers ────────────────────────────────────────────────────────────────────

def _compute_score(ambiguities) -> int:
    deductions = {"High": 20, "Medium": 10, "Low": 5}
    return max(0, 100 - sum(deductions.get(a.severity, 0) for a in ambiguities))

def _score_colour(score: int) -> str:
    return "#10b981" if score >= 75 else "#f59e0b" if score >= 45 else "#ef4444"

def _score_label(score: int) -> str:
    return "🟢 Clear" if score >= 75 else "🟡 Needs Work" if score >= 45 else "🔴 High Risk"

def _highlight_text(text: str, ambiguities) -> str:
    if not ambiguities:
        return f"<div style='font-size:14px;line-height:1.9;white-space:pre-wrap'>{text}</div>"
    spans, seen = [], set()
    for a in ambiguities:
        if a.category == "Missing acceptance criteria":
            continue
        key = (a.start, a.end)
        if key in seen or a.start == a.end:
            continue
        seen.add(key)
        spans.append((a.start, a.end, a.severity.lower()))
    spans.sort(key=lambda x: x[0])
    result, cursor = [], 0
    for start, end, sev in spans:
        if start < cursor:
            continue
        result.append(text[cursor:start])
        result.append(f'<span class="highlight-{sev}">{text[start:end]}</span>')
        cursor = end
    result.append(text[cursor:])
    return f"<div style='font-size:14px;line-height:1.9;white-space:pre-wrap'>{''.join(result)}</div>"

def _render_gauge(ambiguities):
    score  = _compute_score(ambiguities)
    colour = _score_colour(score)
    label  = _score_label(score)
    st.markdown(f"""
<div class="gauge-wrap">
  <div style="font-size:12px;color:#6b7280;margin-bottom:4px">Clarity Score</div>
  <div style="font-size:24px;font-weight:700;color:{colour};margin-bottom:8px">{score} / 100 <small style="font-size:14px;font-weight:400">{label}</small></div>
  <div class="gauge-bar-bg"><div class="gauge-bar" style="width:{score}%;background:{colour}"></div></div>
  <div style="font-size:12px;color:#6b7280;margin-top:4px;text-align:right">{100-score} pt(s) deducted · {len(ambiguities)} issue(s) found</div>
</div>""", unsafe_allow_html=True)

def _severity_banner(severity: str):
    msgs  = {
        "High":   "🔴 <strong>High Risk</strong> — critical ambiguities must be resolved before development.",
        "Medium": "🟡 <strong>Medium Risk</strong> — some terms need clarification; core intent is traceable.",
        "Low":    "🟢 <strong>Low Risk</strong> — requirement is mostly clear; minor improvements suggested.",
    }
    cls = f"sev-banner-{severity.lower()}"
    st.markdown(f'<div class="{cls}">{msgs.get(severity,"")}</div>', unsafe_allow_html=True)

def _render_cards(ambiguities):
    if not ambiguities:
        st.success("✅ No ambiguities detected — this requirement looks clear!")
        return
    badges = {
        "High":   '<span class="badge-high">🔴 High</span>',
        "Medium": '<span class="badge-medium">🟡 Medium</span>',
        "Low":    '<span class="badge-low">🟢 Low</span>',
    }
    for a in ambiguities:
        badge = badges.get(a.severity, "")
        sev   = a.severity.lower()
        st.markdown(f"""
<div class="amb-card {sev}">
  <div style="display:flex;justify-content:space-between;align-items:center;margin-bottom:4px">
    <span class="amb-phrase">"{a.phrase}"</span>{badge}
  </div>
  <div class="amb-category">📂 {a.category}</div>
  <div class="amb-explain">⚠️ {a.explanation}</div>
  <div class="amb-suggest">💡 {a.suggestion}</div>
</div>""", unsafe_allow_html=True)

def _render_questions(questions):
    if not questions:
        st.info("No clarification questions — requirement is sufficiently clear.")
        return
    for i, q in enumerate(questions, 1):
        st.markdown(
            f'<div class="q-item"><span class="q-num">Q{i}</span><span>{q}</span></div>',
            unsafe_allow_html=True,
        )

def _copy_button(text_to_copy: str, key: str):
    import html
    # Escape for JS template literal first
    js_safe = text_to_copy.replace("\\", "\\\\").replace("`", "\\`").replace("$", "\\$").replace("\n", "\\n")
    # Escape for HTML attribute (onclick="...")
    html_safe = html.escape(js_safe, quote=True)
    
    st.markdown(f"""
<button class="copy-btn" onclick="
  navigator.clipboard.writeText(`{html_safe}`)
    .then(()=>{{document.getElementById('ok-{key}').style.display='block';
      setTimeout(()=>document.getElementById('ok-{key}').style.display='none',2000);}})
    .catch(()=>alert('Copy failed — select and copy manually.'));
">📋 Copy to clipboard</button>
<div id="ok-{key}" class="copy-ok">✅ Copied!</div>
""", unsafe_allow_html=True)

def _build_report(input_text: str, result: AnalysisResult) -> str:
    score = _compute_score(result.ambiguities)
    lines = [
        "=" * 60,
        "  REQUIREMENT AMBIGUITY ANALYSIS REPORT",
        "=" * 60,
        f"\nCLARITY SCORE : {score} / 100  ({_score_label(score)})",
        f"OVERALL RISK  : {result.overall_severity}",
        f"SUBJECTIVITY  : {result.subjectivity_score:.2f}  (0=objective, 1=subjective)",
        f"ISSUES FOUND  : {len(result.ambiguities)} "
        f"({sum(1 for a in result.ambiguities if a.severity=='High')} High / "
        f"{sum(1 for a in result.ambiguities if a.severity=='Medium')} Medium / "
        f"{sum(1 for a in result.ambiguities if a.severity=='Low')} Low)",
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
        "\n" + "=" * 60,
        "  Generated by Requirement Ambiguity Detector",
        
        "=" * 60,
    ]
    return "\n".join(lines)


# ── Sidebar ────────────────────────────────────────────────────────────────────

def _render_sidebar():
    with st.sidebar:
        st.markdown("### 🔍 Ambiguity Detector")
        st.markdown("<hr style='margin:8px 0'>", unsafe_allow_html=True)

        # US-11 — Demo samples
        st.markdown("#### 📋 Demo Samples")
        st.caption("Click any sample to load it instantly.")
        for i, s in enumerate(DEMO_SAMPLES):
            score_hint = "🔴" if "High" in s["title"] else "🟡" if "Medium" in s["title"] else "🟢"
            if st.button(f"{score_hint} {s['title']}", key=f"demo_{i}", use_container_width=True):
                st.session_state["req_input"] = s["text"]
                st.session_state["run_analysis"] = True
                st.rerun()

        st.markdown("<hr style='margin:12px 0'>", unsafe_allow_html=True)

        # What it detects
        st.markdown("#### 🧠 What it detects")
        detections = [
            ("🔴 High",   "Vague quantifiers"),
            ("🔴 High",   "Unmeasured performance terms"),
            ("🔴 High",   "Passive voice / missing actor"),
            ("🔴 High",   "Missing acceptance criteria"),
            ("🟡 Medium", "Weak obligation modals"),
            ("🟡 Medium", "Vague time references"),
            ("🟡 Medium", "Incomplete conditionals"),
        ]
        for sev, label in detections:
            st.markdown(f"<div style='font-size:12px;padding:2px 0'>{sev} &nbsp;{label}</div>",
                        unsafe_allow_html=True)

        st.markdown("<hr style='margin:12px 0'>", unsafe_allow_html=True)

        # About
        with st.expander("ℹ️ About this tool"):
            st.markdown("""
**Requirement Ambiguity Detector** helps QA engineers, BAs and developers spot unclear requirements before development starts.



""")


# ── Main ───────────────────────────────────────────────────────────────────────

def main():
    _render_sidebar()

    # Header
    st.markdown("##  Requirement Ambiguity Detector")
    st.markdown(
        "<p style='color:#6b7280;margin-top:-10px'>"
        "Paste a requirement, user story, or acceptance criteria. "
        "Highlights ambiguities, asks clarifying questions, and suggests a cleaner rewrite."
        "</p>",
        unsafe_allow_html=True,
    )
    st.markdown('<hr class="divider">', unsafe_allow_html=True)

    tab_single, tab_batch = st.tabs(["Single Requirement", "Batch Analysis (CSV Upload)"])

    with tab_single:
        left, right = st.columns([1, 1], gap="large")

        with left:
            st.markdown("#### 📝 Input")

            requirement = st.text_area(
                "Paste your requirement here",
                value=st.session_state.get("last_input", ""),
                height=200,
                placeholder=(
                    "Example: The system should respond quickly and handle "
                    "some concurrent users. Data will be validated as needed.\n\n"
                    "→ Or click a Demo Sample in the sidebar to load one instantly."
                ),
                key="req_input",
            )

            col_run, col_clr = st.columns([3, 1])
            with col_run:
                run = st.button("🔍 Analyse", use_container_width=True, type="primary")
            with col_clr:
                def _clear_all():
                    st.session_state.pop("result", None)
                    st.session_state.pop("last_input", None)
                    st.session_state["req_input"] = ""
                    
                st.button("🗑 Clear", use_container_width=True, on_click=_clear_all)

        run_triggered = run or st.session_state.pop("run_analysis", False)

        if run_triggered:
            if not requirement.strip():
                st.warning("Please enter a requirement before analysing.")
            else:
                with st.spinner("Analysing..."):
                    st.session_state["result"]     = analyze(requirement)
                    st.session_state["last_input"] = requirement

        result: AnalysisResult = st.session_state.get("result")
        last_input: str        = st.session_state.get("last_input", "")

        if result:
            with left:
                st.markdown('<hr class="divider">', unsafe_allow_html=True)
                st.markdown("#### 🖍 Highlighted Requirement")
                st.markdown(_highlight_text(last_input, result.ambiguities), unsafe_allow_html=True)
                st.markdown(
                    "<div style='margin-top:6px;font-size:12px;color:#6b7280'>"
                    "<span class='highlight-high'>■</span> High &nbsp;"
                    "<span class='highlight-medium'>■</span> Medium &nbsp;"
                    "<span class='highlight-low'>■</span> Low</div>",
                    unsafe_allow_html=True,
                )

            with right:
                _render_gauge(result.ambiguities)

                high   = sum(1 for a in result.ambiguities if a.severity == "High")
                medium = sum(1 for a in result.ambiguities if a.severity == "Medium")
                low    = sum(1 for a in result.ambiguities if a.severity == "Low")

                m1, m2, m3, m4 = st.columns(4)
                m1.metric("Total",     len(result.ambiguities))
                m2.metric("🔴 High",   high)
                m3.metric("🟡 Medium", medium)
                m4.metric("🟢 Low",    low)
                st.metric("Subjectivity", f"{result.subjectivity_score:.2f}",
                          help="0 = fully objective · 1 = highly subjective")

                st.markdown('<hr class="divider">', unsafe_allow_html=True)
                _severity_banner(result.overall_severity)
                st.markdown('<hr class="divider">', unsafe_allow_html=True)

                tab1, tab2, tab3, tab4 = st.tabs(
                    ["⚠️ Ambiguities", "❓ Questions", "✏️ Rewrite", "📄 Export Report"]
                )

                with tab1:
                    st.markdown(f"**{len(result.ambiguities)} issue(s) found**")
                    _render_cards(result.ambiguities)

                with tab2:
                    st.markdown(f"**{len(result.clarification_questions)} question(s) for your stakeholder**")
                    _render_questions(result.clarification_questions)

                with tab3:
                    st.markdown("**Suggested rewrite guide**")
                    st.markdown(
                        f'<div class="rewrite-box">{result.rewritten}</div>',
                        unsafe_allow_html=True,
                    )
                    _copy_button(result.rewritten, key="rewrite")
                    st.download_button(
                        "⬇ Download rewrite (.txt)",
                        data=result.rewritten,
                        file_name="rewrite_suggestion.txt",
                        mime="text/plain",
                    )

                with tab4:
                    # US-12 — Full exportable report
                    st.markdown("**Full analysis report — ready to share with your team**")
                    report = _build_report(last_input, result)
                    st.code(report, language="text")
                    st.download_button(
                        "⬇ Download full report (.txt)",
                        data=report,
                        file_name="ambiguity_analysis_report.txt",
                        mime="text/plain",
                    )
                    _copy_button(report, key="report")

        else:
            with right:
                st.markdown("#### Results will appear here")
                st.info(
                    "👈 Enter a requirement on the left and click **Analyse**,\n"
                    "or pick one of the **Demo Samples** in the sidebar."
                )


    with tab_batch:
        st.markdown("#### 📁 Upload CSV for Batch Analysis")
        st.info("Upload a CSV file where the **first column** contains the requirements to analyse.")
        uploaded_file = st.file_uploader("Choose a .csv file", type="csv")
        
        if uploaded_file is not None:
            import csv, io
            from batch import analyze_batch
            
            content = uploaded_file.getvalue().decode("utf-8", errors="ignore")
            # Use DictReader to properly map headers
            reader = csv.DictReader(io.StringIO(content))
            
            batch_inputs = []
            if reader.fieldnames:
                # Dynamically find the correct column names
                req_col = next((col for col in reader.fieldnames if col and col.lower().strip() in ["requirement", "text", "description", "user story"]), None)
                id_col = next((col for col in reader.fieldnames if col and col.lower().strip() in ["id", "req id", "requirement id"]), None)
                
                # Fallback if no specific requirement column is named correctly
                if not req_col:
                    req_col = reader.fieldnames[1] if len(reader.fieldnames) > 1 else reader.fieldnames[0]
                
                for row in reader:
                    text = row.get(req_col, "").strip()
                    if not text:
                        continue
                        
                    req_id = row.get(id_col, "").strip() if id_col else ""
                    batch_inputs.append({"id": req_id, "text": text})
            
            if batch_inputs:
                with st.spinner(f"Analysing {len(batch_inputs)} requirements..."):
                    batch_results = analyze_batch(batch_inputs)
                    st.success(f"✅ Analysed {len(batch_results)} requirements!")
                    
                    # --- Summary Metrics Dashboard ---
                    st.markdown("#### 📊 Batch Summary")
                    total_reqs = len(batch_results)
                    ambiguous_reqs = sum(1 for r in batch_results if r["Ambiguity Detected"] == "Yes")
                    critical_reqs = sum(1 for r in batch_results if r["Risk Level"] == "Critical")
                    avg_score = sum(r["Severity Score"] for r in batch_results) / total_reqs if total_reqs else 0
                    
                    # Find most common ambiguity type
                    all_types = []
                    for r in batch_results:
                        if r["Ambiguity Types"] != "None":
                            all_types.extend(r["Ambiguity Types"].split(", "))
                    
                    most_common_type = "None"
                    if all_types:
                        from collections import Counter
                        most_common_type = Counter(all_types).most_common(1)[0][0]

                    m1, m2, m3, m4, m5 = st.columns(5)
                    m1.metric("Total Reqs", total_reqs)
                    m2.metric("Ambiguous %", f"{int((ambiguous_reqs/total_reqs)*100)}%" if total_reqs else "0%")
                    m3.metric("Critical Reqs", critical_reqs)
                    m4.metric("Avg Severity", f"{avg_score:.1f}")
                    m5.metric("Top Issue", most_common_type)
                    st.markdown("<hr style='margin:12px 0'>", unsafe_allow_html=True)
                    # ---------------------------------
                    
                    st.dataframe(batch_results, use_container_width=True)
                    
                    output = io.StringIO()
                    if batch_results:
                        writer = csv.DictWriter(output, fieldnames=batch_results[0].keys())
                        writer.writeheader()
                        writer.writerows(batch_results)
                    csv_data = output.getvalue().encode("utf-8")
                    
                    st.download_button(
                        "⬇ Download Analyzed CSV",
                        data=csv_data,
                        file_name="batch_analysis_results.csv",
                        mime="text/csv",
                        type="primary"
                    )
            else:
                st.warning("No valid requirements found in the uploaded CSV.")

        # Footer
    st.markdown('<hr class="divider">', unsafe_allow_html=True)
    st.markdown(
        "<p style='text-align:center;font-size:12px;color:#9ca3af'>"
        "Powered by spaCy · TextBlob · Streamlit &nbsp;·&nbsp; "
        
        "</p>",
        unsafe_allow_html=True,
    )


if __name__ == "__main__":
    main()
