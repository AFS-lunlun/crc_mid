#!/usr/bin/env python3
"""Streamlit deployment for the Mid-Fusion prognostic web demonstration."""

from __future__ import annotations

import json
from pathlib import Path

import streamlit as st

APP_DIR = Path(__file__).resolve().parent
CASES_JSON = APP_DIR / "cases.json"

SCENARIO_LABELS = {
    "all": "All held-out test cases",
    "discordant_downgrade": "TNM III/IV, model below median, favorable follow-up",
    "discordant_upgrade": "TNM I/II, model above median, adverse follow-up",
    "concordant_low": "Below-median risk, favorable follow-up",
    "concordant_high": "Above-median risk, adverse follow-up",
    "other": "Other test profiles",
}


@st.cache_data
def load_registry() -> dict:
    with CASES_JSON.open(encoding="utf-8") as fh:
        return json.load(fh)


def resolve_image(rel_path: str) -> Path | None:
    path = APP_DIR / rel_path
    return path if path.exists() else None


def filter_cases(cases: list[dict], query: str, scenario: str) -> list[dict]:
    query = query.strip().lower()
    out = []
    for item in cases:
        if scenario != "all" and item["scenarioKind"] != scenario:
            continue
        if query and query not in item["id"].lower() and query not in str(item["tnm"]).lower():
            continue
        out.append(item)
    return out


def render_header(summary: dict) -> None:
    st.markdown(
        """
        ### Interactive Mid-Fusion Prognostic Interface for Rectal Radiotherapy
        **Research demonstration — precomputed held-out test set (no live inference).**
        """
    )
    st.caption(
        "This app retrieves precomputed Mid-fusion model outputs from the independent test set. "
        "Browse by case ID, TNM stage, or illustrative profile category. "
        "Left: clinical and dose context; right: stored predictions, case descriptor, "
        "and Grad-CAM preview when available."
    )
    st.info(
        "Clinical deployment would require DICOM pipelines, identity authentication, and "
        "on-premise inference services. This page is for manuscript demonstration only.",
        icon="ℹ️",
    )
    st.markdown(
        f"**Display threshold:** held-out test median predicted risk = `{summary['threshold']:.4f}` "
        f"({summary.get('thresholdDefinition', '')})"
    )


def render_sidebar(summary: dict, cases: list[dict]) -> tuple[str, str, dict | None]:
    with st.sidebar:
        st.header("Browse test cases")
        query = st.text_input("Search case ID or TNM", placeholder="e.g. 049538-1986 or III")
        scenario = st.selectbox(
            "Profile category",
            options=list(SCENARIO_LABELS.keys()),
            format_func=lambda k: SCENARIO_LABELS[k],
        )
        filtered = filter_cases(cases, query, scenario)
        if not filtered:
            st.warning("No matching cases.")
            return query, scenario, None
        labels = {c["id"]: f"{c['id']} | TNM {c['tnm']} | risk {c['score']}" for c in filtered}
        case_id = st.selectbox("Select case", options=list(labels.keys()), format_func=lambda i: labels[i])
        selected = next(c for c in filtered if c["id"] == case_id)

        with st.expander("Methodology & limitations", expanded=False):
            st.markdown(
                f"""
                - **Model:** {summary.get('modelName', 'Mid-fusion prognostic model')}
                - **Outcome:** {summary.get('outcomeLabel', '5-year death')}
                - **Cohort:** {summary.get('cohortDescription', '')}
                - **Evaluation:** {summary.get('evaluationSplit', '')}
                - **Grad-CAM available:** {summary.get('withGradcam', 0)} / {summary.get('totalTestCases', 0)} cases
                """
            )
            st.markdown(summary.get("browseCategoryRules", ""))
    return query, scenario, selected


def render_case(case: dict) -> None:
    left, right = st.columns(2, gap="large")

    with left:
        st.subheader("Clinical and imaging inputs")
        st.caption("Read-only inputs associated with the stored Mid-fusion prediction.")
        st.markdown(f"**Profile category:** {case['scenario']}")

        for item in case.get("clinicalInputs", []):
            st.text_input(item["label"], value=item["value"], disabled=True, key=f"in_{item['label']}_{case['id']}")

        st.markdown("**Representative dose slice (preprocessed patch)**")
        dose_img = resolve_image(case["inputImage"])
        if dose_img:
            st.image(str(dose_img), use_container_width=True)
        else:
            st.warning("Dose preview image not found.")

    with right:
        st.subheader("Stored prediction and interpretation")
        m1, m2, m3 = st.columns(3)
        m1.metric("Predicted risk", case["score"], case["scoreCaption"])
        m2.metric("Stratification", case["classLabel"], "vs. test median")
        m3.metric("Browse profile", case["scenarioKind"].replace("_", " "), "illustrative")

        st.markdown("**Case descriptor**")
        st.write(case.get("descriptor", ""))

        st.markdown("**Grad-CAM / dose overlay**")
        if case.get("hasGradcam"):
            st.caption("Grad-CAM from the Mid-fusion model, overlaid on a representative dose slice.")
        else:
            st.caption("Grad-CAM not available for this case; showing dose slice only.")
        heat_img = resolve_image(case["heatmapImage"])
        if heat_img:
            st.image(str(heat_img), use_container_width=True)
        else:
            st.warning("Heatmap preview not found.")

        with st.expander("Retrospective test-set reference (not available at inference time)", expanded=False):
            st.markdown(
                """
                Outcome labels below are shown **only** for retrospective auditing of the held-out test set.
                A deployed clinical tool would not display these fields before prediction.
                """
            )
            r1, r2, r3 = st.columns(3)
            event5 = case.get("event5")
            death_label = (
                "Died within 5 years"
                if event5 == 1
                else "Alive beyond 5 years"
                if event5 == 0
                else "NA"
            )
            r1.metric("5-year death", death_label)
            os_evt = case.get("osEvent")
            r2.metric("Overall survival event", "Death" if os_evt == 1 else "Censored/alive" if os_evt == 0 else "NA")
            os_days = case.get("osDays")
            r3.metric("Follow-up (days)", f"{int(os_days)}" if os_days is not None else "NA")


def main() -> None:
    st.set_page_config(
        page_title="CRC Mid-Fusion Prognostic Demo",
        page_icon="🏥",
        layout="wide",
        initial_sidebar_state="expanded",
    )

    if not CASES_JSON.exists():
        st.error("`cases.json` not found. Please regenerate the bundled test-set data before launching the app.")
        st.stop()

    registry = load_registry()
    summary = registry["summary"]
    cases = registry["cases"]

    render_header(summary)
    _, _, selected = render_sidebar(summary, cases)
    if selected is None:
        st.stop()
    render_case(selected)


if __name__ == "__main__":
    main()
