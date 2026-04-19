from __future__ import annotations

import os
import sys
from dataclasses import asdict
from pathlib import Path
from typing import Dict

import streamlit as st
from dotenv import load_dotenv

# Allow `streamlit run app.py` from inside the package directory.
if __package__ in {None, ""}:
    package_dir = Path(__file__).resolve().parent
    project_root = package_dir.parent
    if str(project_root) not in sys.path:
        sys.path.insert(0, str(project_root))

from autosim_agent.utils.render import (
    inject_styles,
    render_architecture_lines,
    render_critique,
    render_hero,
    render_json_block,
    render_pipeline_status,
    render_score_badges,
    render_simulation_player,
    render_spec_summary,
    render_value_pills,
    render_video_artifact_preview,
)
from autosim_agent.utils.scoring import score_delta
from autosim_agent.utils.schemas import PipelineRun, ScenarioInput
from autosim_agent.workflow import AutoSimWorkflow


DEFAULT_INPUT = ScenarioInput(
    scenario_name="Warehouse fire evacuation",
    difficulty="Hard",
    training_goal="low-visibility evacuation, blocked exits, and second-victim triage",
)

PIPELINE_STEPS = [
    "Planning",
    "Storyboarding",
    "Video Generation",
    "Critique",
    "Improvement",
    "Final Comparison",
]


def _run_workflow(workflow: AutoSimWorkflow, scenario_input: ScenarioInput) -> PipelineRun:
    status_box = st.empty()
    progress_bar = st.progress(0)

    def on_status(step: str, progress: float, note: str) -> None:
        progress_bar.progress(min(max(progress, 0.0), 1.0))
        with status_box.container():
            st.markdown("### Pipeline Status")
            render_pipeline_status(PIPELINE_STEPS, step, note)

    result = workflow.run(scenario_input, status_callback=on_status)
    progress_bar.progress(1.0)
    with status_box.container():
        st.markdown("### Pipeline Status")
        render_pipeline_status(PIPELINE_STEPS, "Final Comparison", "Agent loop complete.")
    return result


def _render_submission_readiness(run: PipelineRun) -> None:
    video_modes = [run.version1.video.provider_mode, run.version2.video.provider_mode]
    video_live = all(mode == "live" for mode in video_modes)
    video_meta = run.version2.video.metadata or run.version1.video.metadata or {}
    configured_model = video_meta.get("model", "unknown")
    key_present = bool(video_meta.get("api_key_present"))
    requested_live = bool(video_meta.get("requested_live"))
    fallback_reason = video_meta.get("fallback_reason", "")

    st.markdown("## Submission Readiness")
    if video_live:
        st.success(
            "Current run is using live BytePlus video tasks for both versions. This is aligned with the track rule that video generation must run on BytePlus Seed models."
        )
    else:
        st.warning(
            "Current run is in local demo mode for video generation. The agent loop is strong, but this specific run is not strict final-submission mode for Track 4."
        )
        st.markdown(
            """
            To make the recorded demo track-compliant:
            - set `AUTOSIM_ENABLE_LIVE=1`
            - add a valid `BYTEPLUS_API_KEY`
            - rerun until both Version 1 and Version 2 show live BytePlus video tasks
            """
        )

    st.markdown(
        f"""
        - `Seed 2.0`: planner/orchestration layer via `services/llm_provider.py`
        - `Seedream 5.0`: storyboard image layer via `services/image_provider.py`
        - `Seedance 2.0`: async video task layer via `services/video_provider.py`
        - `Configured video model`: `{configured_model}`
        - `API key detected`: `{"yes" if key_present else "no"}`
        - `Live mode requested`: `{"yes" if requested_live else "no"}`
        - `Current video provider mode`: V1 `{run.version1.video.provider_mode}`, V2 `{run.version2.video.provider_mode}`
        """
    )
    if fallback_reason:
        st.caption(f"Latest fallback reason: {fallback_reason}")


def _show_version_card(label: str, version) -> None:
    st.markdown(f"#### {label}")
    render_simulation_player(version.spec, version.frames, label, height=700)
    render_video_artifact_preview(version.video)
    render_score_badges(version.critique.scores)
    st.caption(version.critique.summary)


def _show_score_delta(run: PipelineRun) -> None:
    delta = score_delta(run.version1.critique.scores, run.version2.critique.scores)
    metrics = {
        "Total Score": (run.version2.critique.scores.total, delta["total"]),
        "Realism": (run.version2.critique.scores.realism, delta["realism"]),
        "Training Value": (run.version2.critique.scores.training_value, delta["training_value"]),
        "Edge Cases": (run.version2.critique.scores.edge_case_usefulness, delta["edge_case_usefulness"]),
    }
    cols = st.columns(len(metrics))
    for column, (label, (value, change)) in zip(cols, metrics.items()):
        with column:
            st.metric(label, value, delta=f"{change:+d} vs V1")


def _render_results(run: PipelineRun) -> None:
    st.markdown("## Simulation Comparison")
    _show_version_card("Version 1 · Baseline", run.version1)
    _show_version_card("Version 2 · Stress-Tested", run.version2)

    _show_score_delta(run)

    st.markdown("### What The Agent Changed")
    for item in run.version2.what_changed:
        st.write(f"- {item}")

    st.markdown("### Why Version 2 Is Better")
    st.write(run.version2.critique.verdict)

    tabs = st.tabs(
        [
            "Scenario Spec",
            "Simulation Notes",
            "Critique Report",
            "Architecture",
        ]
    )

    with tabs[0]:
        col_a, col_b = st.columns(2)
        with col_a:
            st.markdown("#### Version 1 Spec")
            render_spec_summary(run.version1.spec)
            with st.expander("Structured Spec"):
                render_json_block(asdict(run.version1.spec))
        with col_b:
            st.markdown("#### Version 2 Spec")
            render_spec_summary(run.version2.spec)
            with st.expander("Structured Spec"):
                render_json_block(asdict(run.version2.spec))

    with tabs[1]:
        timeline_a, timeline_b = st.columns(2)
        with timeline_a:
            st.markdown("#### Version 1 Dynamics")
            for frame in run.version1.frames:
                st.write(f"- {frame.title}: {frame.scene_description}")
        with timeline_b:
            st.markdown("#### Version 2 Dynamics")
            for frame in run.version2.frames:
                st.write(f"- {frame.title}: {frame.scene_description}")

    with tabs[2]:
        report_a, report_b = st.columns(2)
        with report_a:
            st.markdown("#### Critique: Version 1")
            render_critique(run.version1.critique)
        with report_b:
            st.markdown("#### Validation: Version 2")
            render_critique(run.version2.critique)

    with tabs[3]:
        st.markdown("#### Architecture")
        render_architecture_lines()
        st.write(run.architecture_blurb)
        st.markdown(
            """
            - `Scenario Planner Agent`: uses Seed 2.0-style reasoning to build a structured emergency-response brief.
            - `Storyboard Generator`: uses Seedream 5.0-compatible prompts to turn the brief into four visual states with camera, motion, and lighting cues.
            - `Video Generator`: uses the Seedance 2.0 async task pattern: create task, poll status, retrieve result.
            - `Critic Agent`: scores realism, difficulty, training value, hazard diversity, and edge-case usefulness.
            - `Improvement Agent`: modifies hazards, actor behavior, timing, and visibility to ship a stronger Version 2.
            """
        )
        st.caption("For final submission, record a run where the video provider mode is live BytePlus rather than local mock.")

    st.markdown("## Why This Matters")
    st.write(run.why_it_matters)

    st.markdown("## Future Vision")
    for item in run.future_vision:
        st.write(f"- {item}")


def main() -> None:
    load_dotenv()
    st.set_page_config(
        page_title="AutoSim Agent",
        page_icon="🚨",
        layout="wide",
        initial_sidebar_state="collapsed",
    )
    inject_styles()

    if "autosim_workflow" not in st.session_state:
        st.session_state.autosim_workflow = AutoSimWorkflow()

    workflow: AutoSimWorkflow = st.session_state.autosim_workflow
    render_hero()
    render_value_pills(
        [
            "Live adaptive sim viewer",
            "Version 1 → Critique → Version 2",
            "Local-first demo mode",
            "BytePlus provider abstraction",
        ]
    )

    control_col, summary_col = st.columns([0.95, 1.35])
    with control_col:
        st.markdown("## Control Panel")
        with st.form("controls", clear_on_submit=False):
            scenario_name = st.selectbox(
                "Scenario",
                [
                    "Car accident at night",
                    "Warehouse fire evacuation",
                    "Person collapsing in a public place",
                ],
                index=1,
            )
            difficulty = st.radio("Difficulty", ["Easy", "Medium", "Hard"], index=2, horizontal=True)
            training_goal = st.text_input(
                "Training goal",
                value=DEFAULT_INPUT.training_goal,
                help="Example: triage, evacuation, hazard recognition",
            )
            submitted = st.form_submit_button("Run Agent", use_container_width=True)

    with summary_col:
        st.markdown("## Demo Summary")
        st.markdown(
            """
            - Pick an emergency-response scenario.
            - The planner agent creates a structured simulation brief.
            - The live simulation canvas shows route planning, hazards, and reroutes in real time.
            - The critic scores weaknesses.
            - The improver automatically produces a stronger Version 2.
            """
        )
        st.caption("Inside each simulation: use the hazard intensity slider to expand or reduce fire and smoke live.")
        live_enabled = os.getenv("AUTOSIM_ENABLE_LIVE", "0") == "1"
        has_key = bool(os.getenv("BYTEPLUS_API_KEY") or os.getenv("ARK_API_KEY"))
        if live_enabled and not has_key:
            st.warning("Live BytePlus mode was requested, but no `BYTEPLUS_API_KEY` was found. Falling back to polished local mocks.")
        elif live_enabled and has_key:
            st.info("Live BytePlus mode is enabled where supported. The app will still fall back to local mock artifacts if a call fails.")
        else:
            st.info("Demo mode is active. All assets are generated locally with BytePlus-compatible abstractions, so the MVP is fully runnable today.")

    if "pipeline_run" not in st.session_state:
        with st.spinner("Preparing the default demo scenario..."):
            st.session_state.pipeline_run = _run_workflow(workflow, DEFAULT_INPUT)

    if submitted:
        scenario_input = ScenarioInput(
            scenario_name=scenario_name,
            difficulty=difficulty,
            training_goal=training_goal.strip() or DEFAULT_INPUT.training_goal,
        )
        st.session_state.pipeline_run = _run_workflow(workflow, scenario_input)

    run: PipelineRun = st.session_state.pipeline_run
    _render_submission_readiness(run)
    _render_results(run)


if __name__ == "__main__":
    main()
