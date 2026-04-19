from __future__ import annotations

import html
import json
from pathlib import Path
from typing import Iterable, Sequence

import streamlit as st
import streamlit.components.v1 as components

from autosim_agent.utils.live_sim_player import build_live_sim_markup
from autosim_agent.utils.schemas import CritiqueReport, RubricScores, ScenarioSpec, StoryboardFrame, VideoArtifact
from autosim_agent.utils.simulation import build_simulation_payload


GLOBAL_CSS = """
<style>
  .stApp {
    background:
      radial-gradient(circle at top right, rgba(255,119,71,0.12), transparent 28%),
      radial-gradient(circle at top left, rgba(34,179,195,0.12), transparent 24%),
      linear-gradient(180deg, #081019 0%, #0f1722 100%);
    color: #edf2f7;
  }
  [data-testid="stSidebar"] {
    background: rgba(10, 16, 25, 0.9);
  }
  .hero-card, .glass-card {
    border: 1px solid rgba(255,255,255,0.08);
    background: linear-gradient(180deg, rgba(255,255,255,0.07), rgba(255,255,255,0.03));
    backdrop-filter: blur(8px);
    border-radius: 22px;
    padding: 1.3rem 1.4rem;
    box-shadow: 0 18px 48px rgba(0,0,0,0.22);
  }
  .hero-title {
    font-size: 3rem;
    line-height: 1.05;
    font-weight: 700;
    margin: 0 0 0.35rem 0;
    color: #f8fafc;
  }
  .hero-subtitle {
    font-size: 1.18rem;
    color: #c9d5e3;
    margin-bottom: 0.75rem;
  }
  .eyebrow {
    letter-spacing: 0.18em;
    text-transform: uppercase;
    font-size: 0.76rem;
    color: #f6b374;
    margin-bottom: 0.6rem;
    font-weight: 600;
  }
  .value-pill {
    display: inline-block;
    margin-right: 0.55rem;
    margin-bottom: 0.55rem;
    border-radius: 999px;
    padding: 0.42rem 0.78rem;
    background: rgba(255,255,255,0.08);
    border: 1px solid rgba(255,255,255,0.08);
    color: #dfe7ef;
    font-size: 0.88rem;
  }
  .pipeline-step {
    border-radius: 18px;
    padding: 0.85rem 0.9rem;
    min-height: 98px;
    border: 1px solid rgba(255,255,255,0.08);
    background: rgba(255,255,255,0.04);
  }
  .pipeline-step.active {
    background: linear-gradient(180deg, rgba(255,130,76,0.25), rgba(255,130,76,0.08));
    border-color: rgba(255,164,122,0.44);
  }
  .pipeline-step.done {
    background: linear-gradient(180deg, rgba(60,180,155,0.2), rgba(60,180,155,0.06));
    border-color: rgba(84,219,188,0.34);
  }
  .pipeline-name {
    font-size: 0.9rem;
    font-weight: 700;
    color: #f8fafc;
  }
  .pipeline-note {
    font-size: 0.82rem;
    color: #c8d3de;
    margin-top: 0.35rem;
  }
  .score-badge {
    display: inline-block;
    padding: 0.38rem 0.7rem;
    border-radius: 999px;
    background: rgba(255,255,255,0.07);
    margin-right: 0.35rem;
    margin-bottom: 0.35rem;
    border: 1px solid rgba(255,255,255,0.07);
    font-size: 0.85rem;
  }
  .streamlit-expanderHeader {
    color: #eef2f7;
  }
  .block-container {
    max-width: 1200px;
    padding-top: 1.5rem;
    padding-bottom: 3rem;
  }
</style>
"""


def inject_styles() -> None:
    st.markdown(GLOBAL_CSS, unsafe_allow_html=True)


def render_hero() -> None:
    st.markdown(
        """
        <div class="hero-card">
          <div class="eyebrow">Track 4 · Physical AI + Simulation</div>
          <div class="hero-title">AutoSim Agent</div>
          <div class="hero-subtitle">Self-improving emergency simulation generation for Physical AI training</div>
          <div style="color:#d9e4ef; max-width: 760px;">
            An autonomous loop that plans a scenario, renders keyframes, simulates video output, critiques the result, and automatically ships a stronger Version 2 for emergency-response training.
          </div>
        </div>
        """,
        unsafe_allow_html=True,
    )


def render_value_pills(items: Sequence[str]) -> None:
    html = "".join(f'<span class="value-pill">{item}</span>' for item in items)
    st.markdown(f"<div>{html}</div>", unsafe_allow_html=True)


def render_pipeline_status(steps: Sequence[str], current_step: str, note: str = "") -> None:
    current_index = steps.index(current_step) if current_step in steps else len(steps) - 1
    html_parts = []
    for idx, step in enumerate(steps):
        state = "done" if idx < current_index else "active" if idx == current_index else ""
        detail = note if idx == current_index else ("Completed" if idx < current_index else "Waiting")
        html_parts.append(
            f"""
            <div class="pipeline-step {state}">
              <div class="pipeline-name">{step}</div>
              <div class="pipeline-note">{detail}</div>
            </div>
            """
        )
    columns = st.columns(len(steps))
    for column, html in zip(columns, html_parts):
        with column:
            st.markdown(html, unsafe_allow_html=True)


def render_spec_summary(spec: ScenarioSpec) -> None:
    st.markdown(f"**Objective**  \n{spec.objective}")
    st.markdown(f"**Environment**  \n{spec.environment}")
    st.markdown("**Actors**")
    for item in spec.actors:
        st.write(f"- {item}")
    st.markdown("**Hazards**")
    for item in spec.hazards:
        st.write(f"- {item}")


def render_storyboard_grid(frames: Sequence[StoryboardFrame]) -> None:
    columns = st.columns(len(frames))
    for column, frame in zip(columns, frames):
        with column:
            st.image(frame.render_path, use_container_width=True)
            st.caption(f"{frame.timecode or f'00:{frame.index * 2:02d}'} · {frame.title}")
            st.write(frame.scene_description)


def render_video_artifact_preview(video: VideoArtifact) -> None:
    st.markdown("##### Seedance Output")
    preview_source = video.local_video_path or video.result_url
    if not preview_source:
        st.caption("No video artifact available.")
        return

    if preview_source.lower().endswith(".gif"):
        st.image(preview_source, use_container_width=True)
    else:
        st.video(preview_source)

    st.caption(
        f"Provider: `{video.provider_mode}` · Model: `{video.metadata.get('model', 'unknown')}` · Task: `{video.task_id}`"
    )


def render_simulation_player(
    spec: ScenarioSpec,
    frames: Sequence[StoryboardFrame],
    player_title: str,
    *,
    height: int = 650,
    autoplay: bool = True,
    dwell_ms: int = 2200,
) -> None:
    payload = build_simulation_payload(spec, frames, player_title)
    markup = build_live_sim_markup(
        payload,
        spec_title=spec.title,
        player_title=player_title,
        autoplay=autoplay,
        segment_ms=dwell_ms,
    )
    components.html(markup, height=height, scrolling=False)
    return

    template = """
<style>
  body {
    margin: 0;
    background: transparent;
    font-family: "Avenir Next", "Segoe UI", sans-serif;
    color: #edf2f7;
  }
  .sim-shell {
    border-radius: 22px;
    overflow: hidden;
    border: 1px solid rgba(255,255,255,0.12);
    background:
      radial-gradient(circle at top right, rgba(255,126,88,0.14), transparent 26%),
      radial-gradient(circle at top left, rgba(76,198,201,0.10), transparent 24%),
      linear-gradient(180deg, #0f1722 0%, #09111b 100%);
    box-shadow: 0 18px 46px rgba(0,0,0,0.3);
  }
  .sim-header {
    display: flex;
    justify-content: space-between;
    align-items: center;
    gap: 12px;
    padding: 14px 16px 10px;
  }
  .sim-header-copy {
    display: flex;
    flex-direction: column;
    gap: 4px;
  }
  .sim-kicker {
    font-size: 11px;
    letter-spacing: 0.18em;
    text-transform: uppercase;
    color: #f6bf8c;
  }
  .sim-headline {
    font-size: 21px;
    font-weight: 700;
    color: #f8fafc;
  }
  .sim-subline {
    font-size: 13px;
    color: #cbd5e1;
  }
  .sim-main {
    display: grid;
    grid-template-columns: minmax(0, 1.6fr) minmax(230px, 0.8fr);
    gap: 14px;
    padding: 0 16px 12px;
  }
  .sim-canvas-shell {
    position: relative;
    border-radius: 18px;
    overflow: hidden;
    border: 1px solid rgba(255,255,255,0.08);
    background: linear-gradient(180deg, rgba(4,9,16,0.8), rgba(4,9,16,0.94));
  }
  .sim-canvas-overlay {
    position: absolute;
    inset: 0;
    pointer-events: none;
    display: flex;
    justify-content: space-between;
    align-items: flex-start;
    padding: 14px;
    z-index: 2;
  }
  .sim-event-stack {
    display: flex;
    gap: 8px;
    flex-wrap: wrap;
    max-width: 74%;
  }
  .sim-event {
    padding: 8px 11px;
    border-radius: 999px;
    font-size: 11px;
    letter-spacing: 0.08em;
    text-transform: uppercase;
    border: 1px solid rgba(255,255,255,0.12);
    background: rgba(7, 14, 22, 0.78);
    color: #edf3fa;
    backdrop-filter: blur(10px);
    box-shadow: 0 8px 22px rgba(0,0,0,0.22);
    transition: opacity 160ms linear, transform 160ms linear;
  }
  .sim-event.warning {
    border-color: rgba(245, 183, 77, 0.42);
    color: #ffd495;
  }
  .sim-event.danger {
    border-color: rgba(255, 125, 98, 0.48);
    color: #ffb8a8;
  }
  .sim-event.info {
    border-color: rgba(88, 209, 184, 0.4);
    color: #b9f1e5;
  }
  .sim-svg {
    display: block;
    width: 100%;
    height: auto;
    aspect-ratio: 1000 / 620;
    background: linear-gradient(180deg, #0c1622 0%, #13202f 100%);
  }
  .sim-map-floor {
    fill: rgba(255,255,255,0.03);
  }
  .sim-grid-line {
    stroke: rgba(255,255,255,0.04);
    stroke-width: 1;
  }
  .sim-shelf {
    fill: #4f5f72;
    opacity: 0.84;
    stroke: rgba(255,255,255,0.08);
    stroke-width: 2;
  }
  .sim-exit {
    fill: #38b987;
    opacity: 0.95;
  }
  .sim-exit-label,
  .sim-map-label {
    fill: #e9eef6;
    font-size: 16px;
    font-weight: 600;
  }
  .sim-zone-tag {
    fill: #f4bf87;
    font-size: 14px;
    font-weight: 600;
    letter-spacing: 0.04em;
  }
  .sim-route {
    fill: none;
    stroke-linecap: round;
    stroke-linejoin: round;
    stroke-width: 12;
    filter: drop-shadow(0 0 6px rgba(0,0,0,0.24));
  }
  .sim-route.blocked {
    filter: drop-shadow(0 0 8px rgba(255, 109, 78, 0.32));
  }
  .sim-agent,
  .sim-agent-ring,
  .sim-agent-vision,
  .sim-fire-glow,
  .sim-fire-core,
  .sim-fire-inner,
  .sim-smoke,
  .sim-obstacle,
  .sim-obstacle-detail,
  .sim-visibility {
    transition: none;
  }
  .sim-agent {
    fill: #e8eef6;
  }
  .sim-agent-vision {
    fill: rgba(232, 240, 248, 0.05);
    stroke: rgba(232, 240, 248, 0.15);
    stroke-width: 1.5;
  }
  .sim-agent-ring {
    fill: none;
    stroke: rgba(255,255,255,0.24);
    stroke-width: 3;
  }
  .sim-agent.rerouted {
    fill: #ffd38e;
  }
  .sim-agent.blocked {
    fill: #f58c7b;
  }
  .sim-agent.evacuated {
    fill: #7af0c7;
  }
  .sim-fire-glow {
    fill: rgba(255,122,78,0.28);
  }
  .sim-fire-core {
    fill: #ff6d4e;
  }
  .sim-fire-inner {
    fill: #fde0a3;
  }
  .sim-smoke {
    fill: rgba(114, 124, 138, 0.42);
  }
  .sim-obstacle.barrier {
    fill: rgba(245, 184, 77, 0.25);
    stroke: #f5b74d;
    stroke-width: 3;
  }
  .sim-obstacle.forklift {
    fill: #d98938;
    stroke: rgba(20,24,31,0.28);
    stroke-width: 3;
  }
  .sim-obstacle.vehicle {
    fill: #6b7d95;
    stroke: rgba(255,255,255,0.16);
    stroke-width: 3;
  }
  .sim-obstacle.spill {
    fill: rgba(106, 148, 184, 0.55);
    stroke: rgba(210, 235, 248, 0.35);
    stroke-width: 2;
  }
  .sim-status-panel {
    border-radius: 18px;
    border: 1px solid rgba(255,255,255,0.08);
    background: linear-gradient(180deg, rgba(255,255,255,0.05), rgba(255,255,255,0.025));
    padding: 14px;
    display: flex;
    flex-direction: column;
    gap: 12px;
  }
  .sim-status-header {
    display: flex;
    justify-content: space-between;
    align-items: center;
    gap: 10px;
  }
  .sim-state-chip {
    border-radius: 999px;
    padding: 7px 10px;
    background: rgba(255,255,255,0.06);
    border: 1px solid rgba(255,255,255,0.08);
    font-size: 12px;
    color: #dce6f0;
  }
  .sim-state-grid {
    display: grid;
    grid-template-columns: repeat(2, minmax(0, 1fr));
    gap: 10px;
  }
  .sim-stat {
    border-radius: 14px;
    padding: 12px;
    background: rgba(255,255,255,0.04);
    border: 1px solid rgba(255,255,255,0.06);
  }
  .sim-stat-label {
    font-size: 11px;
    letter-spacing: 0.1em;
    text-transform: uppercase;
    color: #9eb0c4;
    margin-bottom: 6px;
  }
  .sim-stat-value {
    font-size: 20px;
    font-weight: 700;
    color: #f8fafc;
    line-height: 1.1;
  }
  .sim-hazard-list,
  .sim-blocked-list {
    border-radius: 14px;
    padding: 12px;
    background: rgba(255,255,255,0.04);
    border: 1px solid rgba(255,255,255,0.06);
  }
  .sim-section-label {
    font-size: 11px;
    letter-spacing: 0.1em;
    text-transform: uppercase;
    color: #9eb0c4;
    margin-bottom: 8px;
  }
  .sim-list-item {
    font-size: 13px;
    color: #e5edf6;
    margin-bottom: 6px;
  }
  .sim-controls {
    display: grid;
    grid-template-columns: auto 1fr auto;
    gap: 12px;
    align-items: center;
    padding: 0 16px 14px;
  }
  .sim-play-toggle {
    cursor: pointer;
    border: none;
    border-radius: 999px;
    padding: 10px 16px;
    font-size: 13px;
    font-weight: 700;
    color: #07111b;
    background: linear-gradient(135deg, #f3c48d 0%, #ff8f6b 100%);
  }
  .sim-progress {
    position: relative;
    height: 8px;
    border-radius: 999px;
    background: rgba(255,255,255,0.08);
    overflow: hidden;
  }
  .sim-progress-fill {
    position: absolute;
    inset: 0 auto 0 0;
    width: 0%;
    background: linear-gradient(90deg, #ff8f6b 0%, #f4c089 100%);
    border-radius: inherit;
  }
  .sim-readout {
    font-size: 12px;
    color: #cbd5e1;
    white-space: nowrap;
  }
  .sim-timeline {
    display: flex;
    justify-content: space-between;
    gap: 8px;
    padding: 0 16px 16px;
  }
  .sim-marker {
    appearance: none;
    border: none;
    background: transparent;
    padding: 0;
    color: #8ea0b6;
    cursor: pointer;
    display: flex;
    flex-direction: column;
    align-items: center;
    gap: 6px;
    flex: 1 1 0;
  }
  .sim-marker-dot {
    width: 10px;
    height: 10px;
    border-radius: 999px;
    background: rgba(255,255,255,0.18);
    box-shadow: 0 0 0 6px rgba(255,255,255,0.02);
  }
  .sim-marker.active .sim-marker-dot {
    background: #ff9c73;
    box-shadow: 0 0 0 6px rgba(255,156,115,0.18);
  }
  .sim-marker-label {
    font-size: 11px;
    letter-spacing: 0.08em;
    text-transform: uppercase;
  }
  @media (max-width: 900px) {
    .sim-main {
      grid-template-columns: 1fr;
    }
  }
</style>
<div class="sim-shell">
  <div class="sim-header">
    <div class="sim-header-copy">
      <div class="sim-kicker">Top-Down Physical Simulation</div>
      <div class="sim-headline">__PLAYER_TITLE__</div>
      <div class="sim-subline">__SPEC_TITLE__ · __MODE__</div>
    </div>
  </div>
  <div class="sim-main">
    <div class="sim-canvas-shell">
      <svg class="sim-svg" viewBox="0 0 1000 620" preserveAspectRatio="xMidYMid meet">
        <rect class="sim-map-floor" x="0" y="0" width="1000" height="620"></rect>
        <g class="sim-static"></g>
        <g class="sim-routes"></g>
        <g class="sim-fires"></g>
        <g class="sim-obstacles"></g>
        <g class="sim-smokes"></g>
        <rect class="sim-visibility" x="0" y="0" width="1000" height="620" fill="#050A11" opacity="0"></rect>
        <g class="sim-agents"></g>
        <g class="sim-labels"></g>
      </svg>
      <div class="sim-canvas-overlay">
        <div class="sim-event-stack"></div>
      </div>
    </div>
    <aside class="sim-status-panel">
      <div class="sim-status-header">
        <div>
          <div class="sim-section-label">Live State</div>
          <div class="sim-stat-value sim-step-value">Step 1 / __FRAME_COUNT__</div>
        </div>
        <div class="sim-state-chip">Running</div>
      </div>
      <div class="sim-state-grid">
        <div class="sim-stat">
          <div class="sim-stat-label">Time Step</div>
          <div class="sim-stat-value sim-time-value">__FIRST_TIMECODE__</div>
        </div>
        <div class="sim-stat">
          <div class="sim-stat-label">Risk Score</div>
          <div class="sim-stat-value sim-risk-value">0</div>
        </div>
        <div class="sim-stat">
          <div class="sim-stat-label">Visibility</div>
          <div class="sim-stat-value sim-visibility-value">0%</div>
        </div>
        <div class="sim-stat">
          <div class="sim-stat-label">Rerouted</div>
          <div class="sim-stat-value sim-reroute-value">0</div>
        </div>
      </div>
      <div class="sim-hazard-list">
        <div class="sim-section-label">Active Hazards</div>
        <div class="sim-hazard-items"></div>
      </div>
      <div class="sim-blocked-list">
        <div class="sim-section-label">Blocked Paths</div>
        <div class="sim-blocked-items"></div>
      </div>
    </aside>
  </div>
  <div class="sim-controls">
    <button class="sim-play-toggle" type="button">Pause</button>
    <div class="sim-progress"><div class="sim-progress-fill"></div></div>
    <div class="sim-readout">Frame 1 of __FRAME_COUNT__</div>
  </div>
  <div class="sim-timeline"></div>
</div>
<script>
  const payload = __SIMULATION_DATA__;
  const frameData = payload.steps;
  const dwellMs = __DWELL_MS__;
  const autoplay = __AUTOPLAY__;
  const root = document.querySelector(".sim-shell");
  const svg = root.querySelector(".sim-svg");
  const staticLayer = root.querySelector(".sim-static");
  const routesLayer = root.querySelector(".sim-routes");
  const smokesLayer = root.querySelector(".sim-smokes");
  const firesLayer = root.querySelector(".sim-fires");
  const obstaclesLayer = root.querySelector(".sim-obstacles");
  const agentsLayer = root.querySelector(".sim-agents");
  const labelsLayer = root.querySelector(".sim-labels");
  const visibilityOverlay = root.querySelector(".sim-visibility");
  const timeline = root.querySelector(".sim-timeline");
  const playButton = root.querySelector(".sim-play-toggle");
  const progressFill = root.querySelector(".sim-progress-fill");
  const readout = root.querySelector(".sim-readout");
  const stateChip = root.querySelector(".sim-state-chip");
  const stepEl = root.querySelector(".sim-step-value");
  const timeEl = root.querySelector(".sim-time-value");
  const riskEl = root.querySelector(".sim-risk-value");
  const visibilityEl = root.querySelector(".sim-visibility-value");
  const rerouteEl = root.querySelector(".sim-reroute-value");
  const hazardItems = root.querySelector(".sim-hazard-items");
  const blockedItems = root.querySelector(".sim-blocked-items");
  const eventStack = root.querySelector(".sim-event-stack");

  const svgNs = "http://www.w3.org/2000/svg";
  const frames = frameData.map((step) => ({
    ...step,
    routesById: Object.fromEntries((step.routes || []).map((item) => [item.id, item])),
    smokesById: Object.fromEntries((step.smokes || []).map((item) => [item.id, item])),
    firesById: Object.fromEntries((step.fires || []).map((item) => [item.id, item])),
    obstaclesById: Object.fromEntries((step.obstacles || []).map((item) => [item.id, item])),
    agentsById: Object.fromEntries((step.agents || []).map((item) => [item.id, item])),
  }));

  function svgEl(tag, attrs = {}, className = "") {
    const el = document.createElementNS(svgNs, tag);
    Object.entries(attrs).forEach(([key, value]) => el.setAttribute(key, value));
    if (className) el.setAttribute("class", className);
    return el;
  }

  function drawStaticMap() {
    const map = payload.map;
    const boundary = svgEl("rect", { x: 18, y: 18, width: 964, height: 584, rx: 20, fill: "rgba(255,255,255,0.02)", stroke: "rgba(255,255,255,0.08)", "stroke-width": 2 });
    staticLayer.appendChild(boundary);

    if (map.layout === "warehouse") {
      for (let x = 40; x <= 960; x += 60) {
        staticLayer.appendChild(svgEl("line", { x1: x, y1: 30, x2: x, y2: 590 }, "sim-grid-line"));
      }
      for (let y = 40; y <= 580; y += 60) {
        staticLayer.appendChild(svgEl("line", { x1: 30, y1: y, x2: 970, y2: y }, "sim-grid-line"));
      }
      map.shelves.forEach((shelf) => {
        staticLayer.appendChild(svgEl("rect", { x: shelf.x, y: shelf.y, width: shelf.w, height: shelf.h, rx: 8 }, "sim-shelf"));
      });
      const lane = svgEl("rect", { x: 30, y: 270, width: 940, height: 60, fill: "rgba(88, 209, 184, 0.06)" });
      staticLayer.appendChild(lane);
    } else if (map.layout === "intersection") {
      staticLayer.appendChild(svgEl("rect", { x: 0, y: 230, width: 1000, height: 160, fill: "rgba(72,84,102,0.82)" }));
      staticLayer.appendChild(svgEl("rect", { x: 420, y: 0, width: 160, height: 620, fill: "rgba(72,84,102,0.82)" }));
      for (let x = 0; x < 1000; x += 120) {
        staticLayer.appendChild(svgEl("line", { x1: x, y1: 310, x2: x + 60, y2: 310, stroke: "#d8c97f", "stroke-width": 6, opacity: 0.8 }));
      }
      for (let y = 0; y < 620; y += 120) {
        staticLayer.appendChild(svgEl("line", { x1: 500, y1: y, x2: 500, y2: y + 60, stroke: "#d8c97f", "stroke-width": 6, opacity: 0.8 }));
      }
    } else {
      staticLayer.appendChild(svgEl("rect", { x: 18, y: 70, width: 964, height: 480, rx: 26, fill: "rgba(78, 95, 112, 0.22)" }));
      for (let x = 80; x <= 940; x += 90) {
        staticLayer.appendChild(svgEl("line", { x1: x, y1: 90, x2: x, y2: 540 }, "sim-grid-line"));
      }
      for (let y = 120; y <= 520; y += 70) {
        staticLayer.appendChild(svgEl("line", { x1: 50, y1: y, x2: 950, y2: y }, "sim-grid-line"));
      }
      (map.fixtures || []).forEach((fixture) => {
        staticLayer.appendChild(svgEl("rect", { x: fixture.x, y: fixture.y, width: fixture.w, height: fixture.h, rx: 14, fill: "rgba(92, 112, 128, 0.78)", stroke: "rgba(255,255,255,0.08)", "stroke-width": 2 }));
      });
    }

    map.exits.forEach((exit) => {
      staticLayer.appendChild(svgEl("rect", { x: exit.x, y: exit.y, width: exit.w, height: exit.h, rx: 10 }, "sim-exit"));
      const label = svgEl("text", { x: exit.x + exit.w / 2, y: exit.y - 10, "text-anchor": "middle" }, "sim-exit-label");
      label.textContent = exit.label;
      staticLayer.appendChild(label);
    });
  }

  function createDynamicElement(kind) {
    if (kind === "route") {
      return svgEl("polyline", {}, "sim-route");
    }
    if (kind === "smoke") {
      const g = svgEl("g");
      g.appendChild(svgEl("circle", { cx: 0, cy: 0, r: 46 }, "sim-smoke"));
      g.appendChild(svgEl("circle", { cx: -18, cy: -10, r: 30 }, "sim-smoke"));
      g.appendChild(svgEl("circle", { cx: 22, cy: 10, r: 34 }, "sim-smoke"));
      return g;
    }
    if (kind === "fire") {
      const g = svgEl("g", {}, "sim-fire");
      g.appendChild(svgEl("circle", { cx: 0, cy: 0, r: 56 }, "sim-fire-glow"));
      g.appendChild(svgEl("path", { d: "M 0 -48 L -32 8 L 0 52 L 34 8 Z" }, "sim-fire-core"));
      g.appendChild(svgEl("path", { d: "M 0 -28 L -14 8 L 0 28 L 14 8 Z" }, "sim-fire-inner"));
      return g;
    }
    if (kind === "obstacle") {
      const g = svgEl("g");
      g.appendChild(svgEl("rect", { x: 0, y: 0, width: 40, height: 24, rx: 8 }, "sim-obstacle"));
      g.appendChild(svgEl("rect", { x: 8, y: 8, width: 24, height: 8, rx: 4 }, "sim-obstacle-detail"));
      return g;
    }
    if (kind === "agent") {
      const g = svgEl("g");
      g.appendChild(svgEl("circle", { cx: 0, cy: 0, r: 54 }, "sim-agent-vision"));
      g.appendChild(svgEl("circle", { cx: 0, cy: 0, r: 18 }, "sim-agent-ring"));
      g.appendChild(svgEl("circle", { cx: 0, cy: 0, r: 11 }, "sim-agent"));
      return g;
    }
    if (kind === "label") {
      return svgEl("text", { x: 0, y: 0 }, "sim-map-label");
    }
  }

  drawStaticMap();

  frameData.forEach((frame, index) => {
    const marker = document.createElement("button");
    marker.type = "button";
    marker.className = "sim-marker";
    marker.innerHTML = `<span class="sim-marker-dot"></span><span class="sim-marker-label">${frame.timecode}</span>`;
    marker.addEventListener("click", () => jumpTo(index));
    timeline.appendChild(marker);
  });

  const markerEls = Array.from(root.querySelectorAll(".sim-marker"));
  const routeIds = [...new Set(frames.flatMap((step) => (step.routes || []).map((item) => item.id)))];
  const smokeIds = [...new Set(frames.flatMap((step) => (step.smokes || []).map((item) => item.id)))];
  const fireIds = [...new Set(frames.flatMap((step) => (step.fires || []).map((item) => item.id)))];
  const obstacleIds = [...new Set(frames.flatMap((step) => (step.obstacles || []).map((item) => item.id)))];
  const agentIds = [...new Set(frames.flatMap((step) => (step.agents || []).map((item) => item.id)))];
  const maxLabels = Math.max(0, ...frameData.map((step) => (step.labels || []).length));

  const routeEls = Object.fromEntries(routeIds.map((id) => {
    const el = createDynamicElement("route");
    routesLayer.appendChild(el);
    return [id, el];
  }));
  const smokeEls = Object.fromEntries(smokeIds.map((id) => {
    const el = createDynamicElement("smoke");
    smokesLayer.appendChild(el);
    return [id, el];
  }));
  const fireEls = Object.fromEntries(fireIds.map((id) => {
    const el = createDynamicElement("fire");
    firesLayer.appendChild(el);
    return [id, el];
  }));
  const obstacleEls = Object.fromEntries(obstacleIds.map((id) => {
    const el = createDynamicElement("obstacle");
    obstaclesLayer.appendChild(el);
    return [id, el];
  }));
  const agentEls = Object.fromEntries(agentIds.map((id) => {
    const el = createDynamicElement("agent");
    agentsLayer.appendChild(el);
    return [id, el];
  }));
  const labelEls = Array.from({ length: maxLabels }, () => {
    const el = createDynamicElement("label");
    labelsLayer.appendChild(el);
    return el;
  });

  const totalDuration = Math.max(dwellMs, (Math.max(frameData.length - 1, 1)) * dwellMs);
  let playheadMs = 0;
  let isPlaying = autoplay;
  let lastTick = null;

  function updateList(container, items) {
    container.innerHTML = "";
    (items.length ? items : ["Clear"]).forEach((item) => {
      const node = document.createElement("div");
      node.className = "sim-list-item";
      node.textContent = `• ${item}`;
      container.appendChild(node);
    });
  }

  function clamp(value, min = 0, max = 1) {
    return Math.min(max, Math.max(min, value));
  }

  function lerp(a, b, t) {
    return a + (b - a) * t;
  }

  function easeInOut(t) {
    return t < 0.5 ? 4 * t * t * t : 1 - Math.pow(-2 * t + 2, 3) / 2;
  }

  function smoothstep(edge0, edge1, value) {
    const t = clamp((value - edge0) / Math.max(edge1 - edge0, 0.0001));
    return t * t * (3 - 2 * t);
  }

  function hexToRgb(color) {
    if (!color) return [255, 255, 255];
    if (color.startsWith("#")) {
      let hex = color.slice(1);
      if (hex.length === 3) {
        hex = hex.split("").map((char) => char + char).join("");
      }
      const int = Number.parseInt(hex, 16);
      return [(int >> 16) & 255, (int >> 8) & 255, int & 255];
    }
    const match = color.match(/\\d+/g);
    return match ? match.slice(0, 3).map((value) => Number.parseInt(value, 10)) : [255, 255, 255];
  }

  function mixColor(start, end, t) {
    const [sr, sg, sb] = hexToRgb(start || end || "#ffffff");
    const [er, eg, eb] = hexToRgb(end || start || "#ffffff");
    return `rgb(${Math.round(lerp(sr, er, t))}, ${Math.round(lerp(sg, eg, t))}, ${Math.round(lerp(sb, eb, t))})`;
  }

  function interpolatePoints(startPoints, endPoints, t) {
    const count = Math.max(startPoints?.length || 0, endPoints?.length || 0, 2);
    const startAnchor = startPoints?.[0] || endPoints?.[0] || [0, 0];
    const endAnchor = endPoints?.[0] || startAnchor;
    const from = startPoints?.length ? startPoints.map((point) => [...point]) : Array.from({ length: count }, () => [...endAnchor]);
    const to = endPoints?.length ? endPoints.map((point) => [...point]) : Array.from({ length: count }, () => [...startAnchor]);

    while (from.length < count) from.push([...from[from.length - 1]]);
    while (to.length < count) to.push([...to[to.length - 1]]);

    return from.map((point, index) => [
      lerp(point[0], to[index][0], t),
      lerp(point[1], to[index][1], t),
    ]);
  }

  function polylineLength(points) {
    let total = 0;
    for (let index = 1; index < points.length; index += 1) {
      total += Math.hypot(points[index][0] - points[index - 1][0], points[index][1] - points[index - 1][1]);
    }
    return total;
  }

  function smokeRadius(smoke) {
    return 58 * (smoke.scale || 1);
  }

  function fireRadius(fire) {
    return 52 * (fire.scale || 1);
  }

  function smokePenalty(point, smokes) {
    if (!point) return 0;
    return smokes.reduce((maxPenalty, smoke) => {
      const distance = Math.hypot(point.x - smoke.x, point.y - smoke.y);
      const penalty = clamp(1 - distance / Math.max(smokeRadius(smoke) * 1.08, 1), 0, 1) * (smoke.opacity || 0.25);
      return Math.max(maxPenalty, penalty);
    }, 0);
  }

  function firePenalty(point, fires) {
    if (!point) return 0;
    return fires.reduce((maxPenalty, fire) => {
      const distance = Math.hypot(point.x - fire.x, point.y - fire.y);
      const penalty = clamp(1 - distance / Math.max(fireRadius(fire) * 0.9, 1), 0, 1) * (fire.opacity || 1);
      return Math.max(maxPenalty, penalty);
    }, 0);
  }

  function getWindow(ms) {
    if (frames.length === 1) {
      return { index: 0, current: frames[0], next: frames[0], local: 0, eased: 0 };
    }
    const normalized = clamp(ms, 0, totalDuration - 1);
    const index = Math.min(frames.length - 2, Math.floor(normalized / dwellMs));
    const local = (normalized - index * dwellMs) / dwellMs;
    return { index, current: frames[index], next: frames[index + 1] || frames[index], local, eased: easeInOut(local) };
  }

  function interpolateEntity(currentItem, nextItem, t) {
    if (!currentItem && !nextItem) return null;
    const from = currentItem || nextItem;
    const to = nextItem || currentItem;
    return {
      x: lerp(from.x ?? 0, to.x ?? from.x ?? 0, t),
      y: lerp(from.y ?? 0, to.y ?? from.y ?? 0, t),
      scale: lerp(from.scale ?? 1, to.scale ?? from.scale ?? 1, t),
      opacity: lerp(from.opacity ?? (currentItem ? 1 : 0), to.opacity ?? (nextItem ? 1 : 0), t),
      w: lerp(from.w ?? 0, to.w ?? from.w ?? 0, t),
      h: lerp(from.h ?? 0, to.h ?? from.h ?? 0, t),
      label: to.label || from.label || "",
      kind: to.kind || from.kind || "",
      color: to.color || from.color || "#E7EEF7",
      state: to.state || from.state || "moving",
      role: to.role || from.role || "evacuee",
    };
  }

  function toneForEvent(text) {
    if (/blocked|hazard/i.test(text)) return "danger";
    if (/reroute/i.test(text)) return "warning";
    return "info";
  }

  function buildEvents(current, next, local) {
    const collected = new Map();
    const ingest = (items, strength) => {
      (items || []).forEach((item) => {
        const prior = collected.get(item) || 0;
        collected.set(item, Math.max(prior, strength));
      });
    };
    ingest(current.events, 1 - smoothstep(0.62, 1, local));
    ingest(next.events, smoothstep(0.06, 0.42, local));

    if (!collected.size && current.blocked !== next.blocked && next.blocked !== "None") {
      ingest(["Path Blocked"], smoothstep(0.08, 0.35, local));
    }
    if (!collected.size && next.rerouted > current.rerouted) {
      ingest(["Reroute Triggered"], smoothstep(0.12, 0.4, local));
    }
    if (!collected.size && next.fires.length > current.fires.length) {
      ingest(["New Hazard Detected"], smoothstep(0.08, 0.28, local));
    }

    return [...collected.entries()]
      .filter(([, strength]) => strength > 0.02)
      .sort((left, right) => right[1] - left[1])
      .slice(0, 3)
      .map(([text, strength]) => ({ text, strength, tone: toneForEvent(text) }));
  }

  function renderEvents(current, next, local) {
    eventStack.innerHTML = "";
    buildEvents(current, next, local).forEach((event) => {
      const chip = document.createElement("div");
      chip.className = `sim-event ${event.tone}`;
      chip.textContent = event.text;
      chip.style.opacity = event.strength.toFixed(3);
      chip.style.transform = `translateY(${Math.round((1 - event.strength) * 8)}px)`;
      eventStack.appendChild(chip);
    });
  }

  function renderFrame(playhead) {
    const windowState = getWindow(playhead);
    const { index, current, next, local, eased } = windowState;
    const dominant = local < 0.5 ? current : next;
    const visibleIndex = Math.min(frameData.length - 1, local < 0.5 ? index : index + 1);
    const visibilityValue = Math.round(lerp(current.visibility, next.visibility, eased));
    const riskValue = Math.round(lerp(current.risk, next.risk, eased));
    const rerouteValue = Math.round(lerp(current.rerouted, next.rerouted, eased));

    markerEls.forEach((element, markerIndex) => {
      element.classList.toggle("active", markerIndex === visibleIndex);
    });
    readout.textContent = `Frame ${visibleIndex + 1} of ${frameData.length}`;
    stepEl.textContent = `Step ${visibleIndex + 1} / ${frameData.length}`;
    timeEl.textContent = dominant.timecode;
    riskEl.textContent = riskValue;
    visibilityEl.textContent = `${visibilityValue}%`;
    rerouteEl.textContent = rerouteValue;
    stateChip.textContent = isPlaying ? "Running" : "Paused";
    updateList(hazardItems, dominant.hazards || []);
    updateList(blockedItems, dominant.blocked && dominant.blocked !== "None" ? [dominant.blocked] : []);
    progressFill.style.width = `${(playhead / totalDuration) * 100}%`;
    visibilityOverlay.setAttribute("opacity", `${(0.08 + ((100 - visibilityValue) / 100) * 0.48).toFixed(3)}`);
    renderEvents(current, next, local);

    const smokeState = {};
    smokeIds.forEach((id, smokeIndex) => {
      const element = smokeEls[id];
      const smoke = interpolateEntity(current.smokesById[id], next.smokesById[id], eased);
      if (!smoke || smoke.opacity < 0.02) {
        element.style.opacity = 0;
        element.setAttribute("transform", "translate(-200,-200) scale(0.01)");
        return;
      }
      const drift = Math.sin((playhead / 240) + smokeIndex) * 4;
      smokeState[id] = smoke;
      element.style.opacity = smoke.opacity.toFixed(3);
      element.setAttribute("transform", `translate(${smoke.x + drift}, ${smoke.y - drift * 0.4}) scale(${smoke.scale})`);
    });

    const fireState = {};
    fireIds.forEach((id, fireIndex) => {
      const element = fireEls[id];
      const fire = interpolateEntity(current.firesById[id], next.firesById[id], eased);
      if (!fire || fire.opacity < 0.02) {
        element.style.opacity = 0;
        element.setAttribute("transform", "translate(-200,-200) scale(0.01)");
        return;
      }
      const pulse = 1 + Math.sin((playhead / 150) + fireIndex) * 0.05;
      fireState[id] = fire;
      element.style.opacity = fire.opacity.toFixed(3);
      element.setAttribute("transform", `translate(${fire.x}, ${fire.y}) scale(${(fire.scale * pulse).toFixed(3)})`);
    });

    obstacleIds.forEach((id) => {
      const element = obstacleEls[id];
      const obstacle = interpolateEntity(current.obstaclesById[id], next.obstaclesById[id], eased);
      if (!obstacle || obstacle.opacity < 0.02) {
        element.style.opacity = 0;
        element.setAttribute("transform", "translate(-200,-200)");
        return;
      }
      element.style.opacity = obstacle.opacity.toFixed(3);
      element.setAttribute("transform", `translate(${obstacle.x}, ${obstacle.y})`);
      const rect = element.querySelector("rect");
      const detail = element.querySelector(".sim-obstacle-detail");
      rect.setAttribute("width", obstacle.w);
      rect.setAttribute("height", obstacle.h);
      rect.setAttribute("rx", obstacle.kind === "spill" ? 18 : 10);
      rect.setAttribute("class", `sim-obstacle ${obstacle.kind}`);
      detail.setAttribute("width", Math.max(14, obstacle.w * 0.44));
      detail.setAttribute("height", Math.max(6, obstacle.h * 0.18));
      detail.setAttribute("x", Math.max(6, obstacle.w * 0.18));
      detail.setAttribute("y", Math.max(6, obstacle.h * 0.28));
      detail.setAttribute("class", `sim-obstacle-detail ${obstacle.kind}`);
      if (obstacle.kind === "spill") {
        detail.style.opacity = 0;
      } else {
        detail.style.opacity = 1;
        detail.setAttribute("fill", obstacle.kind === "barrier" ? "rgba(20,24,31,0.28)" : "rgba(20,24,31,0.22)");
      }
    });

    routeIds.forEach((id) => {
      const element = routeEls[id];
      const currentRoute = current.routesById[id];
      const nextRoute = next.routesById[id];
      if (!currentRoute && !nextRoute) {
        element.style.opacity = 0;
        return;
      }
      const routePoints = interpolatePoints(currentRoute?.points, nextRoute?.points, currentRoute && nextRoute ? eased : smoothstep(0.05, 0.78, local));
      const length = Math.max(1, polylineLength(routePoints));
      const blocked = Boolean((currentRoute?.blocked && local < 0.45) || nextRoute?.blocked);
      const opacity = lerp(currentRoute?.opacity ?? (currentRoute ? 1 : 0), nextRoute?.opacity ?? (nextRoute ? 1 : 0), eased);
      const color = mixColor(currentRoute?.color || nextRoute?.color || "#58D1B8", nextRoute?.color || currentRoute?.color || "#58D1B8", eased);
      const reveal = !currentRoute && nextRoute ? smoothstep(0.05, 0.7, local) : 1;

      element.style.opacity = opacity.toFixed(3);
      element.setAttribute("points", routePoints.map((point) => `${point[0].toFixed(1)},${point[1].toFixed(1)}`).join(" "));
      element.setAttribute("stroke", color);
      element.classList.toggle("blocked", blocked);
      element.style.strokeWidth = blocked ? "14" : "12";
      if (reveal < 0.995) {
        element.style.strokeDasharray = `${length}`;
        element.style.strokeDashoffset = `${(length * (1 - reveal)).toFixed(2)}`;
      } else if (blocked) {
        element.style.strokeDasharray = "18 12";
        element.style.strokeDashoffset = `${(-playhead / 55).toFixed(2)}`;
      } else {
        element.style.strokeDasharray = "none";
        element.style.strokeDashoffset = "0";
      }
    });

    const activeSmokes = Object.values(smokeState);
    const activeFires = Object.values(fireState);
    agentIds.forEach((id) => {
      const element = agentEls[id];
      const currentAgent = current.agentsById[id];
      const nextAgent = next.agentsById[id];
      if (!currentAgent && !nextAgent) {
        element.style.opacity = 0;
        element.setAttribute("transform", "translate(-200,-200)");
        return;
      }

      const smokeAtCurrent = smokePenalty(currentAgent || nextAgent, activeSmokes);
      const smokeAtNext = smokePenalty(nextAgent || currentAgent, activeSmokes);
      const fireAtCurrent = firePenalty(currentAgent || nextAgent, activeFires);
      const fireAtNext = firePenalty(nextAgent || currentAgent, activeFires);
      const smokeImpact = Math.max(smokeAtCurrent, smokeAtNext);
      const fireImpact = Math.max(fireAtCurrent, fireAtNext);
      let motionT = smokeImpact > 0.12 ? Math.pow(local, 1.7) : eased;
      if ((nextAgent?.state === "blocked" || currentAgent?.state === "blocked") && fireImpact > 0.08) {
        motionT = Math.pow(local, 2.2);
      }

      const agent = interpolateEntity(currentAgent, nextAgent, motionT);
      const currentOpacity = currentAgent ? 1 : 0;
      const nextOpacity = nextAgent ? 1 : 0;
      const agentOpacity = lerp(currentOpacity, nextOpacity, eased);
      const state = local < 0.55 ? currentAgent?.state || nextAgent?.state || "moving" : nextAgent?.state || currentAgent?.state || "moving";
      const body = element.querySelector(".sim-agent");
      const ring = element.querySelector(".sim-agent-ring");
      const vision = element.querySelector(".sim-agent-vision");
      const baseRadius = clamp(58 - smokeImpact * 34 - fireImpact * 14 - ((100 - visibilityValue) * 0.22), 18, 56);

      element.style.opacity = agentOpacity.toFixed(3);
      element.setAttribute("transform", `translate(${agent.x.toFixed(1)}, ${agent.y.toFixed(1)})`);
      body.setAttribute("class", `sim-agent ${state}`);
      body.setAttribute("fill", mixColor(agent.color || "#E7EEF7", smokeImpact > 0.1 ? "#8e99a8" : agent.color || "#E7EEF7", smokeImpact * 0.45));
      ring.setAttribute(
        "stroke",
        state === "blocked"
          ? "rgba(245, 140, 123, 0.9)"
          : state === "rerouted"
            ? "rgba(255, 211, 142, 0.88)"
            : smokeImpact > 0.12
              ? "rgba(198, 208, 220, 0.54)"
              : "rgba(255,255,255,0.24)"
      );
      vision.setAttribute("r", `${baseRadius.toFixed(1)}`);
      vision.setAttribute("fill", `rgba(232, 240, 248, ${(0.07 - smokeImpact * 0.03).toFixed(3)})`);
      vision.setAttribute("stroke", `rgba(232, 240, 248, ${(0.18 - smokeImpact * 0.08).toFixed(3)})`);
    });

    const labelSource = local > 0.32 ? next.labels || current.labels || [] : current.labels || [];
    labelEls.forEach((element, index) => {
      const label = labelSource[index];
      if (!label) {
        element.style.opacity = 0;
        return;
      }
      element.style.opacity = 1;
      element.setAttribute("x", label.x);
      element.setAttribute("y", label.y);
      element.setAttribute("fill", label.color || "#EAEFF5");
      element.textContent = label.text;
      element.setAttribute(
        "class",
        label.text.includes("Fire") || label.text.includes("Smoke") || label.text.includes("Reroute") || label.text.includes("Blocked") || label.text.includes("Hazard")
          ? "sim-zone-tag"
          : "sim-map-label"
      );
    });
  }

  function setPlayButton() {
    playButton.textContent = isPlaying ? "Pause" : "Play";
    stateChip.textContent = isPlaying ? "Running" : "Paused";
  }

  function jumpTo(index) {
    playheadMs = index >= frameData.length - 1 ? totalDuration - 1 : index * dwellMs;
    renderFrame(playheadMs);
    lastTick = null;
  }

  playButton.addEventListener("click", () => {
    isPlaying = !isPlaying;
    setPlayButton();
    lastTick = null;
  });

  function tick(now) {
    if (lastTick === null) {
      lastTick = now;
    }
    const delta = now - lastTick;
    lastTick = now;

    if (isPlaying) {
      playheadMs += delta;
      if (playheadMs >= totalDuration) {
        playheadMs = 0;
      }
    }

    renderFrame(playheadMs);
    requestAnimationFrame(tick);
  }

  renderFrame(playheadMs);
  setPlayButton();
  requestAnimationFrame(tick);
</script>
"""

    markup = (
        template.replace("__SIMULATION_DATA__", json.dumps(payload))
        .replace("__PLAYER_TITLE__", html.escape(player_title))
        .replace("__SPEC_TITLE__", html.escape(spec.title))
        .replace("__MODE__", html.escape(payload.get("mode", "Baseline")))
        .replace("__FRAME_COUNT__", str(len(payload["steps"])))
        .replace("__AUTOPLAY__", "true" if autoplay else "false")
        .replace("__DWELL_MS__", str(dwell_ms))
        .replace("__FIRST_TIMECODE__", html.escape(payload["steps"][0]["timecode"]))
    )
    components.html(markup, height=height, scrolling=False)


def render_score_badges(scores: RubricScores) -> None:
    html = "".join(
        f'<span class="score-badge">{label}: {value}</span>'
        for label, value in {
            "Realism": scores.realism,
            "Difficulty": scores.difficulty,
            "Training Value": scores.training_value,
            "Hazards": scores.hazard_diversity,
            "Edge Cases": scores.edge_case_usefulness,
            "Total": scores.total,
        }.items()
    )
    st.markdown(f"<div>{html}</div>", unsafe_allow_html=True)


def render_critique(report: CritiqueReport) -> None:
    st.markdown(report.summary)
    render_score_badges(report.scores)
    st.markdown("**Critic Notes**")
    for bullet in report.bullets:
        st.write(f"- {bullet}")
    st.markdown("**Improvement Suggestions**")
    for suggestion in report.suggestions:
        st.write(f"- {suggestion}")
    st.caption(report.verdict)


def render_json_block(data: dict) -> None:
    st.code(json.dumps(data, indent=2), language="json")


def build_video_prompt(spec: ScenarioSpec, frames: Sequence[StoryboardFrame]) -> str:
    first_frame = frames[0]
    return (
        f"Emergency-response training simulation for {spec.title}. "
        f"Scene description: {first_frame.scene_description}. "
        f"Environment: {spec.environment}. "
        f"Actors: {', '.join(spec.actors[:4])}. "
        f"Hazards: {', '.join(spec.hazards[:4])}. "
        f"Lighting: {first_frame.lighting}. "
        f"Motion: {first_frame.motion}. "
        f"Camera angle: {first_frame.camera}. "
        f"Realism cues: {', '.join(spec.realism_notes[:4])}. "
        "Keep motion physically plausible, grounded, documentary-like, and suitable for safety training. "
        "--ratio 16:9 --resolution 720p --duration 5 --camerafixed false"
    )


def ensure_output_dirs(base_dir: Path) -> Path:
    outputs = base_dir / "outputs"
    outputs.mkdir(parents=True, exist_ok=True)
    return outputs


def render_architecture_lines() -> None:
    st.markdown(
        """
        `User Input → Scenario Planner → Storyboard Generator → Video Generator → Critic Agent → Improvement Agent → Version 2`
        """
    )
