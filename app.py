import json
import streamlit as st
from truthlens import verify_text
from truthlens.ui import SAMPLES, inject_theme, render_claim_card, render_hero, render_kpis

st.set_page_config(
    page_title="TruthLens AI • Fact & Claim Auditor",
    page_icon="🛡️",
    layout="wide",
    initial_sidebar_state="expanded",
)
inject_theme()

with st.sidebar:
    st.markdown("### 🔑 API Configuration")
    user_api_key = st.text_input(
        "Gemini API Key",
        type="password",
        placeholder="AIzaSy...",
        help="Required. Your key is used only for this session and never stored.",
    )
    st.caption("Get a free key at [Google AI Studio](https://aistudio.google.com/apikey).")

    st.divider()
    st.markdown("### 🛡️ TruthLens Controls")
    st.selectbox("Sample Scenarios", list(SAMPLES.keys()), key="chosen_sample")
    st.button("Load Sample", use_container_width=True, on_click=_load_sample)

def _load_sample() -> None:
    st.session_state["audit_input"] = SAMPLES[st.session_state["chosen_sample"]]


def _clear_audit() -> None:
    st.session_state["audit_input"] = ""
    st.session_state.pop("audit_report", None)


with st.sidebar:
    st.markdown("### 🛡️ TruthLens Controls")
    st.selectbox("Sample Scenarios", list(SAMPLES.keys()), key="chosen_sample")
    st.button("Load Sample", use_container_width=True, on_click=_load_sample)

    st.divider()
    st.markdown("### 🔎 Verdict Filters")
    selected_verdicts = st.multiselect(
        "Show Verdicts",
        options=["SUPPORTED", "CONTRADICTED", "INSUFFICIENT_EVIDENCE"],
        default=["SUPPORTED", "CONTRADICTED", "INSUFFICIENT_EVIDENCE"],
    )
    min_conf = st.slider("Minimum Confidence (%)", min_value=0, max_value=100, value=0, step=5)
    only_review_queue = st.checkbox("Human Review Queue Only", value=False)

render_hero()

if "audit_input" not in st.session_state:
    st.session_state["audit_input"] = SAMPLES["Benchmark: Earth, Space & Constants (7 Claims)"]

text_to_verify = st.text_area(
    "AI-Generated Response or Passage to Audit",
    key="audit_input",
    height=145,
    placeholder="Paste AI-generated output, claims, statistics, or URLs to verify...",
)

b1, b2, _ = st.columns([1.3, 1, 4])
with b1:
    run_audit = st.button("▶ Run Verification", type="primary", use_container_width=True)
with b2:
    st.button("Clear", use_container_width=True, on_click=_clear_audit)

if "run_count" not in st.session_state:
    st.session_state["run_count"] = 0
if "last_run_ts" not in st.session_state:
    st.session_state["last_run_ts"] = 0.0

if run_audit:
    if not user_api_key.strip():
        st.error("Please enter your Gemini API key in the sidebar to run verification.")
    elif not text_to_verify.strip():
        st.warning("Please enter text before running verification.")
    else:
        try:
            with st.spinner("Decomposing claims, querying live sources, and auditing..."):
                st.session_state["audit_report"] = verify_text(text_to_verify, api_key=user_api_key)
        except Exception as exc:
            st.error(f"Verification failed (check that your Gemini API key is valid): {exc}")
            
if "audit_report" in st.session_state:
    report = st.session_state["audit_report"]
    render_kpis(report)
    st.markdown("<br>", unsafe_allow_html=True)

    tab_claims, tab_review, tab_json = st.tabs([
        f"📋 Claim-by-Claim Audit ({report['total_claims']})",
        f"⚠️ Human Review Queue ({report['needs_review']})",
        "🧾 Raw JSON Report",
    ])

    with tab_claims:
        visible = [
            c for c in report["claims"]
            if c["verdict"] in selected_verdicts
            and c["confidence"] >= min_conf
            and (not only_review_queue or c["needs_human_review"])
        ]
        if not visible:
            st.info("No claims match the active sidebar filters.")
        else:
            for claim_item in visible:
                render_claim_card(claim_item)

    with tab_review:
        queued = [c for c in report["claims"] if c["needs_human_review"]]
        if not queued:
            st.success("All claims met confidence thresholds — no items require human review.")
        else:
            for claim_item in queued:
                render_claim_card(claim_item)

    with tab_json:
        st.download_button(
            label="⬇️ Download Audit Report (JSON)",
            data=json.dumps(report, indent=2),
            file_name="truthlens_audit_report.json",
            mime="application/json",
        )
        st.code(json.dumps(report, indent=2), language="json")
