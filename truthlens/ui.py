import html
from pathlib import Path
import streamlit as st

SAMPLES = {
    "Benchmark: Earth, Space & Constants (7 Claims)": (
        "Water covers approximately 71% of Earth's surface, and the Pacific Ocean is the largest ocean. "
        "Earth is the fourth planet from the Sun and has two natural moons. "
        "The speed of light in a vacuum is exactly 299,792,458 meters per second. "
        "The Great Wall of China is visible from the Moon with the naked eye, and Mount Everest is approximately 8,849 meters tall."
    ),
    "Math & Quantitative Audit": (
        "There are 24 hours in a day, which equals 24 * 60 = 1440 minutes. "
        "A circle with a radius of 10 has an area of 3.14159 * 100 = 350.0."
    ),
    "Citation & Historical Fact Check": (
        "According to https://www.nasa.gov, Apollo 11 landed on the Moon in July 1969. "
        "However, humans first walked on Mars in 1997."
    ),
}


def inject_theme() -> None:
    css_path = Path(__file__).resolve().parent.parent / "assets" / "style.css"
    if css_path.exists():
        st.markdown(f"<style>{css_path.read_text(encoding='utf-8')}</style>", unsafe_allow_html=True)


def render_hero() -> None:
    st.markdown(
        '<div class="hero-banner">'
        '<div class="hero-title">🛡️ TruthLens AI</div>'
        '<div class="hero-sub">Automated Claim Decomposition • Live Evidence Retrieval • AST Math &amp; Citation Verification</div>'
        "</div>",
        unsafe_allow_html=True,
    )


def render_kpis(report: dict) -> None:
    cols = st.columns(5)
    kpis = [
        ("Total Claims", report["total_claims"], "#f8fafc"),
        ("Supported", report["supported"], "#34d399"),
        ("Contradicted", report["contradicted"], "#f87171"),
        ("Review Queue", report["needs_review"], "#c4b5fd"),
        ("Runtime", f"{report['elapsed_seconds']}s", "#38bdf8"),
    ]
    for col, (label, val, color) in zip(cols, kpis):
        with col:
            st.markdown(
                f'<div class="kpi-card"><div class="kpi-label">{label}</div>'
                f'<div class="kpi-value" style="color:{color};">{val}</div></div>',
                unsafe_allow_html=True,
            )


def render_claim_card(item: dict) -> None:
    verdict = item["verdict"]
    badge_cls = {
        "SUPPORTED": "badge-supported",
        "CONTRADICTED": "badge-contradicted",
    }.get(verdict, "badge-insufficient")

    review_html = '<span class="badge badge-review">Human Review</span>' if item["needs_human_review"] else ""
    safe_claim = html.escape(item["claim_text"])

    with st.container(border=True):
        st.markdown(
            f'<div style="display:flex; justify-content:space-between; align-items:center; flex-wrap:wrap; gap:0.5rem;">'
            f'<span style="font-weight:700; color:#94a3b8; font-size:0.85rem;">{item["claim_id"]}</span>'
            f'<div><span class="badge {badge_cls}">{verdict} • {item["confidence"]}%</span>{review_html}</div>'
            f"</div>"
            f'<div style="font-size:1.05rem; font-weight:600; color:#f8fafc; margin:0.5rem 0 0.65rem 0;">'
            f'"{safe_claim}"'
            f"</div>",
            unsafe_allow_html=True,
        )
        st.write(item["reasoning"])

        if item.get("correction"):
            st.error(f"**Grounded Correction:** {item['correction']}")

        if item.get("sources"):
            with st.expander(f"Evidence & Source Citations ({len(item['sources'])})"):
                for s in item["sources"]:
                    stance = s["stance"].upper()
                    stance_color = {"SUPPORTED": "#34d399", "CONTRADICTED": "#f87171"}.get(stance, "#94a3b8")
                    safe_quote = html.escape(s["key_quote"])
                    st.markdown(
                        f"<span style='color:{stance_color}; font-weight:700; font-size:0.8rem;'>[{stance}]</span> "
                        f"<a href='{s['url']}' target='_blank' style='color:#60a5fa; text-decoration:none;'>{s['url']}</a>"
                        f"<div class='evidence-quote'>\"{safe_quote}\"</div>",
                        unsafe_allow_html=True,
                    )