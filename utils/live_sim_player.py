from __future__ import annotations

import html
import json


def _narrative_line(payload: dict) -> str:
    scenario = payload.get("scenario")
    if scenario == "warehouse_fire":
        return "Evacuation begins -> fire spreads -> visibility drops -> path blocked -> system reroutes"
    if scenario == "car_accident_night":
        return "Crash detected -> fire risk rises -> smoke spreads -> lane blocked -> responders reroute"
    return "Crowd shifts -> hazard grows -> visibility drops -> route constricts -> agents adapt"


def build_live_sim_markup(
    payload: dict,
    *,
    spec_title: str,
    player_title: str,
    autoplay: bool,
    segment_ms: int,
) -> str:
    default_intensity = 38 if payload.get("mode") == "Baseline" else 76
    narrative = _narrative_line(payload)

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
    align-items: flex-start;
    gap: 12px;
    padding: 14px 16px 10px;
  }
  .sim-header-copy {
    display: flex;
    flex-direction: column;
    gap: 4px;
    min-width: 0;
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
  .sim-narrative {
    font-size: 12px;
    color: #d9e4ef;
    letter-spacing: 0.03em;
    padding-top: 2px;
  }
  .sim-run-tag,
  .sim-live-indicator {
    display: inline-flex;
    align-items: center;
    gap: 8px;
    border-radius: 999px;
    padding: 8px 12px;
    background: rgba(255,255,255,0.05);
    border: 1px solid rgba(255,255,255,0.08);
    font-size: 12px;
    color: #dfe8f2;
    white-space: nowrap;
  }
  .sim-run-dot {
    width: 9px;
    height: 9px;
    border-radius: 999px;
    background: #63f0c0;
    box-shadow: 0 0 0 6px rgba(99, 240, 192, 0.12);
  }
  .sim-main {
    display: grid;
    grid-template-columns: minmax(0, 1.72fr) minmax(220px, 0.68fr);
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
  .sim-svg {
    display: block;
    width: 100%;
    height: auto;
    aspect-ratio: 1000 / 620;
    background: linear-gradient(180deg, #0c1622 0%, #13202f 100%);
  }
  .sim-canvas-overlay {
    position: absolute;
    inset: 0;
    z-index: 2;
    pointer-events: none;
    display: flex;
    flex-direction: column;
    justify-content: space-between;
    padding: 14px;
  }
  .sim-overlay-top {
    display: flex;
    justify-content: space-between;
    align-items: flex-start;
    gap: 12px;
  }
  .sim-legend {
    pointer-events: auto;
    width: min(248px, 48%);
    border-radius: 14px;
    padding: 10px 11px;
    background: rgba(7, 14, 22, 0.78);
    border: 1px solid rgba(255,255,255,0.10);
    backdrop-filter: blur(12px);
    box-shadow: 0 10px 28px rgba(0,0,0,0.22);
  }
  .sim-legend-title {
    font-size: 10px;
    letter-spacing: 0.12em;
    text-transform: uppercase;
    color: #8fa3b8;
    margin-bottom: 8px;
  }
  .sim-legend-grid {
    display: grid;
    grid-template-columns: repeat(2, minmax(0, 1fr));
    gap: 8px 10px;
  }
  .sim-legend-item {
    display: flex;
    align-items: center;
    gap: 7px;
    font-size: 11px;
    color: #ebf2f8;
  }
  .sim-legend-icon {
    width: 20px;
    height: 20px;
    flex: 0 0 20px;
  }
  .sim-event-stack {
    display: flex;
    gap: 8px;
    flex-wrap: wrap;
    justify-content: flex-end;
    max-width: 56%;
  }
  .sim-event-chip,
  .sim-decision-banner {
    padding: 8px 12px;
    border-radius: 999px;
    border: 1px solid rgba(255,255,255,0.12);
    background: rgba(7, 14, 22, 0.82);
    backdrop-filter: blur(12px);
    box-shadow: 0 10px 28px rgba(0,0,0,0.22);
    font-size: 12px;
    letter-spacing: 0.06em;
    text-transform: uppercase;
    color: #eff4fb;
    transition: opacity 160ms linear, transform 160ms linear;
  }
  .sim-event-chip.danger,
  .sim-decision-banner.danger {
    color: #ffc2b3;
    border-color: rgba(255, 125, 98, 0.44);
  }
  .sim-event-chip.warning,
  .sim-decision-banner.warning {
    color: #ffd89c;
    border-color: rgba(245, 183, 77, 0.42);
  }
  .sim-event-chip.info,
  .sim-decision-banner.info {
    color: #c9fff1;
    border-color: rgba(88, 209, 184, 0.34);
  }
  .sim-overlay-bottom {
    display: flex;
    justify-content: center;
    align-items: flex-end;
    min-height: 60px;
  }
  .sim-decision-banner {
    font-size: 13px;
    font-weight: 700;
    letter-spacing: 0.04em;
    opacity: 0;
    transform: translateY(8px);
  }
  .sim-decision-banner.active {
    opacity: 1;
    transform: translateY(0);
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
    opacity: 0.88;
    stroke: rgba(255,255,255,0.08);
    stroke-width: 2;
  }
  .sim-route {
    fill: none;
    stroke-linecap: round;
    stroke-linejoin: round;
    stroke-width: 12;
    filter: drop-shadow(0 0 6px rgba(0,0,0,0.24));
  }
  .sim-route.blocked {
    filter: drop-shadow(0 0 8px rgba(255, 109, 78, 0.34));
  }
  .sim-cause-link {
    fill: none;
    stroke: rgba(255,255,255,0.18);
    stroke-width: 2;
    stroke-dasharray: 10 10;
  }
  .sim-object-label,
  .sim-map-label,
  .sim-exit-label {
    font-size: 14px;
    font-weight: 700;
    letter-spacing: 0.02em;
    fill: #edf4fa;
    paint-order: stroke;
    stroke: rgba(9, 16, 25, 0.92);
    stroke-width: 4px;
    stroke-linejoin: round;
  }
  .sim-map-label {
    font-size: 15px;
  }
  .sim-zone-tag {
    fill: #f4bf87;
  }
  .sim-low-vis-label {
    fill: #d4dbe4;
  }
  .sim-exit-label {
    fill: #d9ffe7;
  }
  .sim-exit-frame {
    fill: rgba(47, 185, 135, 0.24);
    stroke: #38b987;
    stroke-width: 3;
  }
  .sim-exit-door {
    fill: rgba(56, 185, 135, 0.92);
  }
  .sim-exit-open {
    fill: rgba(10, 16, 25, 0.84);
  }
  .sim-exit-knob {
    fill: #d7fff0;
  }
  .sim-agent-vision,
  .sim-fire-glow,
  .sim-fire-core,
  .sim-fire-inner,
  .sim-smoke-cloud,
  .sim-obstacle,
  .sim-obstacle-detail,
  .sim-visibility,
  .sim-alert-flash {
    transition: none;
  }
  .sim-agent-vision {
    fill: rgba(232, 240, 248, 0.05);
    stroke: rgba(232, 240, 248, 0.16);
    stroke-width: 1.5;
  }
  .sim-agent-ring {
    fill: none;
    stroke: rgba(255,255,255,0.24);
    stroke-width: 3;
  }
  .sim-agent-symbol .sim-agent-head {
    fill: #e8eef6;
    stroke: rgba(7,14,22,0.28);
    stroke-width: 1.2;
  }
  .sim-agent-symbol .sim-agent-line {
    stroke: #e8eef6;
    stroke-width: 3.6;
    stroke-linecap: round;
    stroke-linejoin: round;
    fill: none;
  }
  .sim-agent-symbol .sim-agent-vest,
  .sim-agent-symbol .sim-agent-badge,
  .sim-agent-symbol .sim-agent-badge-mark,
  .sim-agent-symbol .sim-agent-strike {
    opacity: 0;
  }
  .sim-agent-symbol.evacuee .sim-agent-head {
    fill: #eef3f8;
  }
  .sim-agent-symbol.evacuee .sim-agent-line {
    stroke: #eef3f8;
  }
  .sim-agent-symbol.responder .sim-agent-head {
    fill: #7de8d0;
  }
  .sim-agent-symbol.responder .sim-agent-line {
    stroke: #7de8d0;
  }
  .sim-agent-symbol.responder .sim-agent-vest {
    fill: #ffcf66;
    opacity: 1;
  }
  .sim-agent-symbol.responder .sim-agent-badge {
    fill: #0d8d75;
    opacity: 1;
  }
  .sim-agent-symbol.responder .sim-agent-badge-mark {
    opacity: 1;
    stroke: #f8fdff;
    stroke-width: 1.8;
    stroke-linecap: round;
  }
  .sim-agent-symbol.injured .sim-agent-head {
    fill: #f5b27a;
  }
  .sim-agent-symbol.injured .sim-agent-line {
    stroke: #f5b27a;
  }
  .sim-agent-symbol.injured .sim-agent-badge {
    fill: #cc5046;
    opacity: 1;
  }
  .sim-agent-symbol.injured .sim-agent-badge-mark {
    opacity: 1;
    stroke: #fff8f7;
    stroke-width: 1.8;
    stroke-linecap: round;
  }
  .sim-agent-symbol.injured .sim-agent-strike {
    opacity: 1;
    stroke: #ffd7cf;
    stroke-width: 1.8;
    stroke-linecap: round;
  }
  .sim-fire-glow {
    fill: rgba(255,122,78,0.32);
  }
  .sim-fire-core {
    fill: #ff6d4e;
  }
  .sim-fire-inner {
    fill: #fde0a3;
  }
  .sim-smoke-cloud {
    fill: rgba(138, 147, 160, 0.44);
  }
  .sim-obstacle.barrier {
    fill: rgba(245, 184, 77, 0.26);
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
  .sim-obstacle-label {
    fill: #f1f6fb;
    font-size: 12px;
    font-weight: 700;
    text-anchor: middle;
    paint-order: stroke;
    stroke: rgba(9, 16, 25, 0.92);
    stroke-width: 4px;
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
  .sim-stat-grid {
    display: grid;
    grid-template-columns: 1fr;
    gap: 10px;
  }
  .sim-stat,
  .sim-hazard-card,
  .sim-slider-card,
  .sim-log-card {
    border-radius: 14px;
    padding: 12px;
    background: rgba(255,255,255,0.04);
    border: 1px solid rgba(255,255,255,0.06);
  }
  .sim-stat-label,
  .sim-section-label {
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
  .sim-list-item {
    font-size: 13px;
    color: #e5edf6;
    margin-bottom: 6px;
  }
  .sim-footer {
    padding: 0 16px 14px;
    display: flex;
    flex-direction: column;
    gap: 12px;
  }
  .sim-controls {
    display: flex;
    justify-content: space-between;
    align-items: center;
    gap: 12px;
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
  .sim-live-strip {
    display: flex;
    align-items: center;
    gap: 10px;
    color: #d4dfeb;
    font-size: 13px;
  }
  .sim-live-time {
    font-size: 14px;
    font-weight: 700;
    color: #f8fafc;
  }
  .sim-progress-rail {
    position: relative;
    flex: 1 1 auto;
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
  .sim-footer-grid {
    display: grid;
    grid-template-columns: minmax(220px, 0.72fr) minmax(0, 1.28fr);
    gap: 12px;
  }
  .sim-intensity-row {
    display: flex;
    justify-content: space-between;
    align-items: center;
    gap: 10px;
    margin-bottom: 10px;
  }
  .sim-intensity-value {
    font-size: 18px;
    font-weight: 700;
    color: #f8fafc;
  }
  .sim-range {
    width: 100%;
    accent-color: #ff9c73;
  }
  .sim-range-note {
    font-size: 12px;
    color: #b7c4d1;
    margin-top: 8px;
  }
  .sim-log-list {
    display: flex;
    flex-direction: column;
    gap: 7px;
    max-height: 146px;
    overflow: hidden;
  }
  .sim-log-entry {
    border-radius: 12px;
    padding: 9px 10px;
    background: rgba(255,255,255,0.04);
    border: 1px solid rgba(255,255,255,0.06);
    display: flex;
    gap: 8px;
    align-items: flex-start;
  }
  .sim-log-time {
    font-size: 11px;
    color: #96a8bc;
    min-width: 44px;
    padding-top: 2px;
  }
  .sim-log-text {
    font-size: 12px;
    color: #eaf1f8;
    line-height: 1.4;
  }
  @media (max-width: 960px) {
    .sim-main {
      grid-template-columns: 1fr;
    }
    .sim-legend {
      width: min(260px, 58%);
    }
    .sim-event-stack {
      max-width: 42%;
    }
    .sim-footer-grid {
      grid-template-columns: 1fr;
    }
  }
  @media (max-width: 720px) {
    .sim-overlay-top {
      flex-direction: column;
    }
    .sim-legend {
      width: min(280px, 100%);
    }
    .sim-event-stack {
      max-width: 100%;
      justify-content: flex-start;
    }
    .sim-controls {
      flex-direction: column;
      align-items: stretch;
    }
  }
</style>
<div class="sim-shell">
  <div class="sim-header">
    <div class="sim-header-copy">
      <div class="sim-kicker">Top-Down Physical Simulation</div>
      <div class="sim-headline">__PLAYER_TITLE__</div>
      <div class="sim-subline">__SPEC_TITLE__ · __MODE__</div>
      <div class="sim-narrative">__NARRATIVE__</div>
    </div>
    <div class="sim-run-tag"><span class="sim-run-dot"></span><span class="sim-run-state">Simulation Running</span></div>
  </div>
  <div class="sim-main">
    <div class="sim-canvas-shell">
      <svg class="sim-svg" viewBox="0 0 1000 620" preserveAspectRatio="xMidYMid meet">
        <rect class="sim-map-floor" x="0" y="0" width="1000" height="620"></rect>
        <g class="sim-static"></g>
        <g class="sim-cause-links"></g>
        <g class="sim-routes"></g>
        <g class="sim-fires"></g>
        <g class="sim-obstacles"></g>
        <g class="sim-smokes"></g>
        <rect class="sim-visibility" x="0" y="0" width="1000" height="620" fill="#050A11" opacity="0"></rect>
        <rect class="sim-alert-flash" x="0" y="0" width="1000" height="620" fill="#ff5e49" opacity="0"></rect>
        <g class="sim-agents"></g>
        <g class="sim-labels"></g>
      </svg>
      <div class="sim-canvas-overlay">
        <div class="sim-overlay-top">
          <div class="sim-legend">
            <div class="sim-legend-title">Legend</div>
            <div class="sim-legend-grid">
              <div class="sim-legend-item">
                <svg class="sim-legend-icon" viewBox="0 0 24 24">
                  <circle cx="12" cy="5" r="3" fill="#eef3f8"></circle>
                  <path d="M12 8 L12 15 M7 11 L17 11 M12 15 L8 22 M12 15 L16 22" stroke="#eef3f8" stroke-width="2.2" stroke-linecap="round"></path>
                </svg>
                <span>Evacuee</span>
              </div>
              <div class="sim-legend-item">
                <svg class="sim-legend-icon" viewBox="0 0 24 24">
                  <circle cx="12" cy="5" r="3" fill="#7de8d0"></circle>
                  <path d="M12 8 L12 15 M7 11 L17 11 M12 15 L8 22 M12 15 L16 22" stroke="#7de8d0" stroke-width="2.2" stroke-linecap="round"></path>
                  <path d="M9 10 L12 13 L15 10" fill="#ffcf66"></path>
                </svg>
                <span>Responder</span>
              </div>
              <div class="sim-legend-item">
                <svg class="sim-legend-icon" viewBox="0 0 24 24">
                  <circle cx="12" cy="5" r="3" fill="#f5b27a"></circle>
                  <path d="M12 8 L12 15 M7 11 L17 11 M12 15 L8 22 M12 15 L16 22" stroke="#f5b27a" stroke-width="2.2" stroke-linecap="round"></path>
                  <path d="M6 7 L18 19" stroke="#ffd7cf" stroke-width="2"></path>
                </svg>
                <span>Injured</span>
              </div>
              <div class="sim-legend-item">
                <svg class="sim-legend-icon" viewBox="0 0 24 24">
                  <path d="M12 2 C15 6, 17 8, 17 12 C17 16, 14.5 20, 12 22 C9.5 20, 7 16, 7 12 C7 8, 9 6, 12 2 Z" fill="#ff6d4e"></path>
                  <path d="M12 7 C13.8 9, 14.5 10.5, 14.5 12.5 C14.5 14.6, 13.2 16.8, 12 17.8 C10.8 16.8, 9.5 14.6, 9.5 12.5 C9.5 10.5, 10.2 9, 12 7 Z" fill="#fde0a3"></path>
                </svg>
                <span>Fire Zone</span>
              </div>
              <div class="sim-legend-item">
                <svg class="sim-legend-icon" viewBox="0 0 24 24">
                  <circle cx="9" cy="12" r="5" fill="rgba(138,147,160,0.55)"></circle>
                  <circle cx="14" cy="10" r="4.5" fill="rgba(138,147,160,0.45)"></circle>
                  <circle cx="16.5" cy="13" r="4" fill="rgba(138,147,160,0.4)"></circle>
                </svg>
                <span>Low Visibility</span>
              </div>
              <div class="sim-legend-item">
                <svg class="sim-legend-icon" viewBox="0 0 24 24">
                  <rect x="4" y="6" width="16" height="12" rx="2.5" fill="rgba(245,184,77,0.32)" stroke="#f5b74d" stroke-width="1.6"></rect>
                </svg>
                <span>Obstacle</span>
              </div>
              <div class="sim-legend-item">
                <svg class="sim-legend-icon" viewBox="0 0 24 24">
                  <rect x="6" y="4" width="12" height="16" rx="2" fill="rgba(47,185,135,0.22)" stroke="#38b987" stroke-width="1.6"></rect>
                  <rect x="10" y="5.8" width="6" height="12.5" rx="1.2" fill="#38b987"></rect>
                  <circle cx="14.7" cy="12" r="1" fill="#d7fff0"></circle>
                </svg>
                <span>Exit</span>
              </div>
            </div>
          </div>
          <div class="sim-event-stack"></div>
        </div>
        <div class="sim-overlay-bottom">
          <div class="sim-decision-banner"></div>
        </div>
      </div>
    </div>
    <aside class="sim-status-panel">
      <div class="sim-status-header">
        <div>
          <div class="sim-section-label">Live State</div>
          <div class="sim-stat-value sim-running-copy">Simulation Running</div>
        </div>
        <div class="sim-state-chip">Running</div>
      </div>
      <div class="sim-stat-grid">
        <div class="sim-stat">
          <div class="sim-stat-label">Time</div>
          <div class="sim-stat-value sim-time-value">00:00.0</div>
        </div>
        <div class="sim-stat">
          <div class="sim-stat-label">Risk Score</div>
          <div class="sim-stat-value sim-risk-value">0</div>
        </div>
        <div class="sim-stat">
          <div class="sim-stat-label">Visibility</div>
          <div class="sim-stat-value sim-visibility-value">0%</div>
        </div>
      </div>
      <div class="sim-hazard-card">
        <div class="sim-section-label">Active Hazards</div>
        <div class="sim-hazard-items"></div>
      </div>
    </aside>
  </div>
  <div class="sim-footer">
    <div class="sim-controls">
      <button class="sim-play-toggle" type="button">Pause</button>
      <div class="sim-live-strip">
        <span class="sim-run-dot"></span>
        <span class="sim-live-indicator">Simulation Running</span>
        <span class="sim-live-time">00:00.0</span>
      </div>
      <div class="sim-progress-rail"><div class="sim-progress-fill"></div></div>
    </div>
    <div class="sim-footer-grid">
      <div class="sim-slider-card">
        <div class="sim-section-label">Hazard Intensity</div>
        <div class="sim-intensity-row">
          <div class="sim-intensity-value sim-intensity-text">__DEFAULT_INTENSITY__%</div>
          <div class="sim-state-chip">Live Control</div>
        </div>
        <input class="sim-range" type="range" min="20" max="100" step="1" value="__DEFAULT_INTENSITY__" />
        <div class="sim-range-note">Low expands slowly. High creates denser smoke, stronger fire glow, and faster route failure.</div>
      </div>
      <div class="sim-log-card">
        <div class="sim-section-label">Agent Reasoning Log</div>
        <div class="sim-log-list"></div>
      </div>
    </div>
  </div>
</div>
<script>
  const payload = __SIMULATION_DATA__;
  const anchors = payload.steps.map((step) => ({
    ...step,
    routesById: Object.fromEntries((step.routes || []).map((item) => [item.id, item])),
    smokesById: Object.fromEntries((step.smokes || []).map((item) => [item.id, item])),
    firesById: Object.fromEntries((step.fires || []).map((item) => [item.id, item])),
    obstaclesById: Object.fromEntries((step.obstacles || []).map((item) => [item.id, item])),
    agentsById: Object.fromEntries((step.agents || []).map((item) => [item.id, item])),
  }));

  const segmentMs = __SEGMENT_MS__;
  const totalDuration = Math.max(segmentMs, Math.max(anchors.length - 1, 1) * segmentMs);
  const svgNs = "http://www.w3.org/2000/svg";
  const root = document.querySelector(".sim-shell");
  const staticLayer = root.querySelector(".sim-static");
  const causeLinksLayer = root.querySelector(".sim-cause-links");
  const routesLayer = root.querySelector(".sim-routes");
  const firesLayer = root.querySelector(".sim-fires");
  const obstaclesLayer = root.querySelector(".sim-obstacles");
  const smokesLayer = root.querySelector(".sim-smokes");
  const visibilityOverlay = root.querySelector(".sim-visibility");
  const alertFlash = root.querySelector(".sim-alert-flash");
  const agentsLayer = root.querySelector(".sim-agents");
  const labelsLayer = root.querySelector(".sim-labels");
  const eventStack = root.querySelector(".sim-event-stack");
  const decisionBanner = root.querySelector(".sim-decision-banner");
  const stateChip = root.querySelector(".sim-state-chip");
  const runningCopy = root.querySelector(".sim-running-copy");
  const runState = root.querySelector(".sim-run-state");
  const liveIndicator = root.querySelector(".sim-live-indicator");
  const timeEl = root.querySelector(".sim-time-value");
  const riskEl = root.querySelector(".sim-risk-value");
  const visibilityEl = root.querySelector(".sim-visibility-value");
  const hazardItems = root.querySelector(".sim-hazard-items");
  const rangeInput = root.querySelector(".sim-range");
  const intensityText = root.querySelector(".sim-intensity-text");
  const logList = root.querySelector(".sim-log-list");
  const liveTime = root.querySelector(".sim-live-time");
  const progressFill = root.querySelector(".sim-progress-fill");
  const playButton = root.querySelector(".sim-play-toggle");

  const routeIds = [...new Set(anchors.flatMap((step) => (step.routes || []).map((item) => item.id)))];
  const smokeIds = [...new Set(anchors.flatMap((step) => (step.smokes || []).map((item) => item.id)))];
  const fireIds = [...new Set(anchors.flatMap((step) => (step.fires || []).map((item) => item.id)))];
  const obstacleIds = [...new Set(anchors.flatMap((step) => (step.obstacles || []).map((item) => item.id)))];
  const agentIds = [...new Set(anchors.flatMap((step) => (step.agents || []).map((item) => item.id)))];
  const maxLabels = Math.max(0, ...anchors.map((step) => (step.labels || []).length));
  const agentIndexMap = Object.fromEntries([...agentIds].sort().map((id, index) => [id, index]));
  const staticBlockers = [
    ...((payload.map.shelves || []).map((shelf, index) => ({ id: `shelf-${index}`, kind: "shelf", x: shelf.x, y: shelf.y, w: shelf.w, h: shelf.h, opacity: 1 }))),
    ...((payload.map.fixtures || []).map((fixture, index) => ({ id: `fixture-${index}`, kind: "fixture", x: fixture.x, y: fixture.y, w: fixture.w, h: fixture.h, opacity: 1 }))),
  ];

  let playheadMs = 0;
  let lastTick = null;
  let isPlaying = __AUTOPLAY__;
  let hazardScale = __DEFAULT_INTENSITY__ / 100;
  let lastPhaseIndex = -1;
  let logEntries = [];
  let lastDeltaMs = 16;
  let agentMotionState = {};
  let agentRouteMemory = {};

  function svgEl(tag, attrs = {}, className = "") {
    const el = document.createElementNS(svgNs, tag);
    Object.entries(attrs).forEach(([key, value]) => el.setAttribute(key, value));
    if (className) el.setAttribute("class", className);
    return el;
  }

  function drawStaticMap() {
    const map = payload.map;
    staticLayer.appendChild(svgEl("rect", { x: 18, y: 18, width: 964, height: 584, rx: 20, fill: "rgba(255,255,255,0.02)", stroke: "rgba(255,255,255,0.08)", "stroke-width": 2 }));
    if (map.layout === "warehouse") {
      for (let x = 40; x <= 960; x += 60) {
        staticLayer.appendChild(svgEl("line", { x1: x, y1: 30, x2: x, y2: 590 }, "sim-grid-line"));
      }
      for (let y = 40; y <= 580; y += 60) {
        staticLayer.appendChild(svgEl("line", { x1: 30, y1: y, x2: 970, y2: y }, "sim-grid-line"));
      }
      (map.shelves || []).forEach((shelf) => {
        staticLayer.appendChild(svgEl("rect", { x: shelf.x, y: shelf.y, width: shelf.w, height: shelf.h, rx: 8 }, "sim-shelf"));
      });
      staticLayer.appendChild(svgEl("rect", { x: 30, y: 270, width: 940, height: 60, fill: "rgba(88, 209, 184, 0.06)" }));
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

    (map.exits || []).forEach((exit) => {
      const g = svgEl("g");
      g.appendChild(svgEl("rect", { x: exit.x - 4, y: exit.y - 4, width: exit.w + 8, height: exit.h + 8, rx: 10 }, "sim-exit-frame"));
      g.appendChild(svgEl("rect", { x: exit.x + exit.w * 0.2, y: exit.y + 4, width: exit.w * 0.62, height: exit.h - 8, rx: 5 }, "sim-exit-door"));
      g.appendChild(svgEl("rect", { x: exit.x + exit.w * 0.34, y: exit.y + 8, width: exit.w * 0.28, height: exit.h - 16, rx: 3 }, "sim-exit-open"));
      g.appendChild(svgEl("circle", { cx: exit.x + exit.w * 0.57, cy: exit.y + exit.h * 0.52, r: 2.2 }, "sim-exit-knob"));
      const label = svgEl("text", { x: exit.x + exit.w / 2, y: exit.y - 12, "text-anchor": "middle" }, "sim-exit-label");
      label.textContent = exit.label;
      g.appendChild(label);
      staticLayer.appendChild(g);
    });
  }

  function createDynamicElement(kind) {
    if (kind === "route") return svgEl("polyline", {}, "sim-route");
    if (kind === "causeLink") return svgEl("path", {}, "sim-cause-link");
    if (kind === "smoke") {
      const g = svgEl("g");
      g.appendChild(svgEl("circle", { cx: -18, cy: 0, r: 30 }, "sim-smoke-cloud"));
      g.appendChild(svgEl("circle", { cx: 10, cy: -8, r: 28 }, "sim-smoke-cloud"));
      g.appendChild(svgEl("circle", { cx: 35, cy: 8, r: 24 }, "sim-smoke-cloud"));
      g.appendChild(svgEl("text", { x: 6, y: 54, "text-anchor": "middle" }, "sim-object-label sim-low-vis-label"));
      return g;
    }
    if (kind === "fire") {
      const g = svgEl("g");
      g.appendChild(svgEl("circle", { cx: 0, cy: 0, r: 54 }, "sim-fire-glow"));
      g.appendChild(svgEl("path", { d: "M 0 -50 C 14 -30, 32 -8, 32 14 C 32 34, 18 48, 0 60 C -18 48, -32 34, -32 14 C -32 -8, -14 -30, 0 -50 Z" }, "sim-fire-core"));
      g.appendChild(svgEl("path", { d: "M 0 -20 C 9 -8, 15 2, 15 14 C 15 24, 8 32, 0 38 C -8 32, -15 24, -15 14 C -15 2, -9 -8, 0 -20 Z" }, "sim-fire-inner"));
      g.appendChild(svgEl("text", { x: 0, y: -68, "text-anchor": "middle" }, "sim-object-label sim-zone-tag"));
      return g;
    }
    if (kind === "obstacle") {
      const g = svgEl("g");
      g.appendChild(svgEl("rect", { x: 0, y: 0, width: 40, height: 24, rx: 8 }, "sim-obstacle"));
      g.appendChild(svgEl("rect", { x: 8, y: 8, width: 24, height: 8, rx: 4 }, "sim-obstacle-detail"));
      g.appendChild(svgEl("text", { x: 20, y: -8 }, "sim-obstacle-label"));
      return g;
    }
    if (kind === "agent") {
      const g = svgEl("g");
      g.appendChild(svgEl("circle", { cx: 0, cy: 0, r: 54 }, "sim-agent-vision"));
      g.appendChild(svgEl("circle", { cx: 0, cy: 0, r: 18 }, "sim-agent-ring"));
      const icon = svgEl("g", {}, "sim-agent-symbol evacuee");
      icon.appendChild(svgEl("circle", { cx: 0, cy: -14, r: 5.5 }, "sim-agent-head"));
      icon.appendChild(svgEl("line", { x1: 0, y1: -8, x2: 0, y2: 8 }, "sim-agent-line"));
      icon.appendChild(svgEl("line", { x1: -7, y1: -1, x2: 7, y2: -1 }, "sim-agent-line"));
      icon.appendChild(svgEl("line", { x1: 0, y1: 8, x2: -6, y2: 20 }, "sim-agent-line"));
      icon.appendChild(svgEl("line", { x1: 0, y1: 8, x2: 6, y2: 20 }, "sim-agent-line"));
      icon.appendChild(svgEl("path", { d: "M -5 -3 L 0 4 L 5 -3" }, "sim-agent-vest"));
      icon.appendChild(svgEl("circle", { cx: 9, cy: -11, r: 4.5 }, "sim-agent-badge"));
      icon.appendChild(svgEl("line", { x1: 9, y1: -13, x2: 9, y2: -9 }, "sim-agent-badge-mark"));
      icon.appendChild(svgEl("line", { x1: 7, y1: -11, x2: 11, y2: -11 }, "sim-agent-badge-mark"));
      icon.appendChild(svgEl("line", { x1: -8, y1: -6, x2: 8, y2: 16 }, "sim-agent-strike"));
      g.appendChild(icon);
      return g;
    }
    if (kind === "label") return svgEl("text", { x: 0, y: 0 }, "sim-map-label");
    return svgEl("g");
  }

  drawStaticMap();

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
  const causeLinkEls = [createDynamicElement("causeLink"), createDynamicElement("causeLink")];
  causeLinkEls.forEach((el) => causeLinksLayer.appendChild(el));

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

  function formatTime(ms) {
    const seconds = Math.max(0, ms) / 1000;
    const minutes = Math.floor(seconds / 60);
    const remainder = seconds - minutes * 60;
    return `${String(minutes).padStart(2, "0")}:${remainder.toFixed(1).padStart(4, "0")}`;
  }

  function hexToRgb(color) {
    if (!color) return [255, 255, 255];
    if (color.startsWith("#")) {
      let hex = color.slice(1);
      if (hex.length === 3) hex = hex.split("").map((char) => char + char).join("");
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

  function pointAtProgress(points, progress) {
    if (!points || points.length < 2) {
      return { x: 0, y: 0, tx: 1, ty: 0, nx: 0, ny: 1 };
    }
    const total = Math.max(polylineLength(points), 1);
    const target = clamp(progress, 0, 1) * total;
    let traversed = 0;
    for (let index = 1; index < points.length; index += 1) {
      const start = points[index - 1];
      const end = points[index];
      const dx = end[0] - start[0];
      const dy = end[1] - start[1];
      const length = Math.hypot(dx, dy) || 1;
      if (traversed + length >= target || index === points.length - 1) {
        const segmentT = clamp((target - traversed) / length, 0, 1);
        const tx = dx / length;
        const ty = dy / length;
        return {
          x: lerp(start[0], end[0], segmentT),
          y: lerp(start[1], end[1], segmentT),
          tx,
          ty,
          nx: -ty,
          ny: tx,
        };
      }
      traversed += length;
    }
    const last = points[points.length - 1];
    const prev = points[points.length - 2];
    const dx = last[0] - prev[0];
    const dy = last[1] - prev[1];
    const length = Math.hypot(dx, dy) || 1;
    const tx = dx / length;
    const ty = dy / length;
    return { x: last[0], y: last[1], tx, ty, nx: -ty, ny: tx };
  }

  function projectPointToPolyline(points, point) {
    if (!points || points.length < 2 || !point) {
      return { progress: 0, distance: 0, x: point?.x || 0, y: point?.y || 0, tx: 1, ty: 0, nx: 0, ny: 1 };
    }
    const total = Math.max(polylineLength(points), 1);
    let traversed = 0;
    let best = {
      progress: 0,
      distance: Number.POSITIVE_INFINITY,
      x: points[0][0],
      y: points[0][1],
      tx: 1,
      ty: 0,
      nx: 0,
      ny: 1,
    };

    for (let index = 1; index < points.length; index += 1) {
      const start = points[index - 1];
      const end = points[index];
      const dx = end[0] - start[0];
      const dy = end[1] - start[1];
      const length = Math.hypot(dx, dy) || 1;
      const ux = dx / length;
      const uy = dy / length;
      const projectionT = clamp((((point.x - start[0]) * dx) + ((point.y - start[1]) * dy)) / Math.max(dx * dx + dy * dy, 1), 0, 1);
      const px = lerp(start[0], end[0], projectionT);
      const py = lerp(start[1], end[1], projectionT);
      const distance = Math.hypot(point.x - px, point.y - py);
      if (distance < best.distance) {
        best = {
          progress: (traversed + length * projectionT) / total,
          distance,
          x: px,
          y: py,
          tx: ux,
          ty: uy,
          nx: -uy,
          ny: ux,
        };
      }
      traversed += length;
    }

    return best;
  }

  function routePreference(route, preferAlternate = false) {
    const signature = `${route?.id || ""} ${route?.label || ""}`.toLowerCase();
    if (preferAlternate) {
      if (/(reroute|backup|exit b|ems)/.test(signature)) return 0;
      if (/(primary|exit a|safe lane)/.test(signature)) return 140;
    } else {
      if (/(primary|exit a|safe lane)/.test(signature)) return 0;
      if (/(reroute|backup|exit b|ems)/.test(signature)) return 40;
    }
    return 10;
  }

  function chooseRouteForAgent(step, agentPoint, preferAlternate = false, allowBlocked = false, lockedRouteId = null) {
    const routes = (step.routes || []).filter((route) => allowBlocked || !route.blocked);
    if (!routes.length) return null;
    return routes
      .map((route) => {
        const projection = projectPointToPolyline(route.points || [], agentPoint);
        const lockBias = lockedRouteId && route.id === lockedRouteId ? -120 : 0;
        const score = projection.distance + routePreference(route, preferAlternate) + (route.blocked ? 300 : 0) + lockBias;
        return { route, projection, score };
      })
      .sort((left, right) => left.score - right.score)[0];
  }

  function blockageProgress(route, step) {
    if (!route || !route.points || route.points.length < 2) return 0.86;
    const blockers = (step.obstacles || []).filter(
      (obstacle) => (obstacle.label || "").toLowerCase().includes("block") || obstacle.kind === "barrier"
    );
    if (!blockers.length) return 0.86;
    let best = 0.86;
    blockers.forEach((obstacle) => {
      const projection = projectPointToPolyline(route.points, {
        x: obstacle.x + obstacle.w / 2,
        y: obstacle.y + obstacle.h / 2,
      });
      best = Math.min(best, clamp(projection.progress - 0.05, 0.12, 0.92));
    });
    return best;
  }

  function laneOffsetForAgent(agentId, roleClass = "evacuee") {
    const basePattern = [-18, -9, 0, 9, 18, -27, 27];
    const index = agentIndexMap[agentId] ?? 0;
    const value = basePattern[index % basePattern.length] + Math.floor(index / basePattern.length) * 4;
    if (roleClass === "responder") return value + 8;
    if (roleClass === "injured") return value - 4;
    return value;
  }

  function longitudinalBiasForAgent(agentId) {
    const pattern = [0, -0.03, -0.06, 0.04, 0.07, -0.08, 0.11];
    const index = agentIndexMap[agentId] ?? 0;
    return pattern[index % pattern.length];
  }

  function smokeRadius(smoke) {
    return 58 * (smoke.scale || 1) * (0.65 + hazardScale * 0.85);
  }

  function fireRadius(fire) {
    return 52 * (fire.scale || 1) * (0.72 + hazardScale * 0.8);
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
    if (anchors.length === 1) {
      return { index: 0, current: anchors[0], next: anchors[0], local: 0, eased: 0 };
    }
    const normalized = clamp(ms, 0, totalDuration - 1);
    const index = Math.min(anchors.length - 2, Math.floor(normalized / segmentMs));
    const local = (normalized - index * segmentMs) / segmentMs;
    return { index, current: anchors[index], next: anchors[index + 1] || anchors[index], local, eased: easeInOut(local) };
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

  function activeSolidObstacles(current, next, t) {
    const dynamic = obstacleIds
      .map((id) => interpolateEntity(current.obstaclesById[id], next.obstaclesById[id], t))
      .filter((item) => item && (item.opacity || 0) > 0.15);
    return [...staticBlockers, ...dynamic];
  }

  function inferEvents(current, next) {
    const bucket = new Set([...(next.events || [])]);
    if (current.blocked !== next.blocked && next.blocked !== "None") bucket.add("Path Blocked");
    if ((next.rerouted || 0) > (current.rerouted || 0)) bucket.add("Reroute Triggered");
    if ((next.fires || []).length > (current.fires || []).length) bucket.add("New Hazard Detected");
    if ((next.visibility || 100) < (current.visibility || 100) - 8) bucket.add("Visibility Dropping");
    return [...bucket];
  }

  function toneForEvent(text) {
    if (/blocked|hazard/i.test(text)) return "danger";
    if (/reroute/i.test(text)) return "warning";
    return "info";
  }

  function buildVisibleEvents(current, next, local) {
    return inferEvents(current, next)
      .map((text) => {
        let strength = smoothstep(0.06, 0.28, local);
        if (/reroute/i.test(text)) strength = Math.max(strength, smoothstep(0.28, 0.55, local));
        if (/visibility/i.test(text)) strength = Math.max(strength, smoothstep(0.3, 0.85, local));
        return { text, strength, tone: toneForEvent(text) };
      })
      .filter((item) => item.strength > 0.02)
      .slice(0, 3);
  }

  function renderVisibleEvents(current, next, local) {
    eventStack.innerHTML = "";
    buildVisibleEvents(current, next, local).forEach((event) => {
      const chip = document.createElement("div");
      chip.className = `sim-event-chip ${event.tone}`;
      chip.textContent = event.text;
      chip.style.opacity = event.strength.toFixed(3);
      chip.style.transform = `translateY(${Math.round((1 - event.strength) * 8)}px)`;
      eventStack.appendChild(chip);
    });
  }

  function getDecisionBanner(current, next, local) {
    const events = inferEvents(current, next);
    if (events.includes("New Hazard Detected") && local < 0.18) {
      return { text: "New Hazard Detected", tone: "danger", strength: smoothstep(0.02, 0.12, local) };
    }
    if (events.includes("Path Blocked") && local < 0.24) {
      return { text: "Path blocked - recomputing route", tone: "danger", strength: smoothstep(0.02, 0.12, local) };
    }
    if (events.includes("Reroute Triggered") && local > 0.24 && local < 0.74) {
      const rerouteLabel = (next.routes || []).find((route) => !route.blocked && route.label)?.label || "alternate route";
      return {
        text: `Rerouted to ${rerouteLabel} due to lower risk`,
        tone: "warning",
        strength: 1 - Math.abs(local - 0.5) / 0.28,
      };
    }
    return null;
  }

  function renderDecisionBanner(current, next, local) {
    const banner = getDecisionBanner(current, next, local);
    if (!banner) {
      decisionBanner.className = "sim-decision-banner";
      decisionBanner.textContent = "";
      return;
    }
    decisionBanner.className = `sim-decision-banner ${banner.tone} active`;
    decisionBanner.textContent = banner.text;
    decisionBanner.style.opacity = clamp(banner.strength, 0.16, 1).toFixed(3);
  }

  function renderLog() {
    logList.innerHTML = "";
    logEntries.forEach((entry) => {
      const row = document.createElement("div");
      row.className = "sim-log-entry";
      row.innerHTML = `<div class="sim-log-time">${entry.time}</div><div class="sim-log-text">${entry.text}</div>`;
      logList.appendChild(row);
    });
  }

  function pushLog(message, timeMs = playheadMs) {
    logEntries = [{ time: formatTime(timeMs), text: message }, ...logEntries].slice(0, 5);
    renderLog();
  }

  function phaseMessages(current, next) {
    const messages = [];
    const events = inferEvents(current, next);
    if (events.includes("New Hazard Detected")) messages.push("Secondary ignition detected near the lower corridor.");
    if (events.includes("Path Blocked")) messages.push(`Path blocked by ${next.blocked.toLowerCase()}.`);
    if (events.includes("Path Blocked")) messages.push("Path blocked - recomputing route.");
    if (events.includes("Reroute Triggered")) {
      const rerouteLabel = (next.routes || []).find((route) => !route.blocked && route.label)?.label || "safe exit";
      messages.push(`Rerouted to ${rerouteLabel} due to lower risk.`);
    }
    if ((next.visibility || 100) < (current.visibility || 100) - 8) messages.push("Smoke density increased; movement slowed in low visibility.");
    return messages;
  }

  function setPlayState() {
    const text = isPlaying ? "Simulation Running" : "Simulation Paused";
    playButton.textContent = isPlaying ? "Pause" : "Play";
    stateChip.textContent = isPlaying ? "Running" : "Paused";
    runningCopy.textContent = text;
    runState.textContent = text;
    liveIndicator.textContent = text;
  }

  function pointOutsideRect(point, obstacle) {
    const padding = obstacle.kind === "barrier" ? 12 : obstacle.kind === "shelf" || obstacle.kind === "fixture" ? 10 : 7;
    const left = obstacle.x - padding;
    const right = obstacle.x + obstacle.w + padding;
    const top = obstacle.y - padding;
    const bottom = obstacle.y + obstacle.h + padding;
    const closestX = Math.min(Math.max(point.x, left), right);
    const closestY = Math.min(Math.max(point.y, top), bottom);
    const dx = point.x - closestX;
    const dy = point.y - closestY;
    const distance = Math.hypot(dx, dy);
    if (distance < 0.001 && point.x > left && point.x < right && point.y > top && point.y < bottom) {
      const choices = [
        { axis: "x", delta: -1, value: Math.abs(point.x - left) },
        { axis: "x", delta: 1, value: Math.abs(point.x - right) },
        { axis: "y", delta: -1, value: Math.abs(point.y - top) },
        { axis: "y", delta: 1, value: Math.abs(point.y - bottom) },
      ].sort((a, b) => a.value - b.value)[0];
      if (choices.axis === "x") point.x += choices.delta * (padding + 2);
      if (choices.axis === "y") point.y += choices.delta * (padding + 2);
      return point;
    }
    if (distance < padding) {
      const push = (padding - distance) / Math.max(distance, 1) * 12;
      point.x += dx * push;
      point.y += dy * push;
    }
    return point;
  }

  function repelFromFire(point, fire) {
    const radius = fireRadius(fire) + 26;
    const dx = point.x - fire.x;
    const dy = point.y - fire.y;
    const distance = Math.hypot(dx, dy) || 1;
    if (distance < radius) {
      const push = (radius - distance) / radius * 34;
      point.x += (dx / distance) * push;
      point.y += (dy / distance) * push;
    }
    return point;
  }

  function separateAgents(agentSnapshots) {
    for (let iteration = 0; iteration < 2; iteration += 1) {
      for (let i = 0; i < agentSnapshots.length; i += 1) {
        for (let j = i + 1; j < agentSnapshots.length; j += 1) {
          const a = agentSnapshots[i];
          const b = agentSnapshots[j];
          const dx = b.x - a.x;
          const dy = b.y - a.y;
          const distance = Math.hypot(dx, dy) || 0.01;
          const minDistance = 30;
          if (distance < minDistance) {
            const push = (minDistance - distance) / 2;
            const ux = dx / distance;
            const uy = dy / distance;
            a.x -= ux * push;
            a.y -= uy * push;
            b.x += ux * push;
            b.y += uy * push;
          }
        }
      }
    }
    return agentSnapshots;
  }

  function drawCauseLinks(fires, smokes) {
    const fire = fires[0];
    const smoke = smokes[0];
    if (fire && smoke) {
      causeLinkEls[0].setAttribute("d", `M ${fire.x} ${fire.y} C ${fire.x + 35} ${fire.y - 50}, ${smoke.x - 60} ${smoke.y - 34}, ${smoke.x} ${smoke.y}`);
      causeLinkEls[0].style.opacity = 0.42;
    } else {
      causeLinkEls[0].style.opacity = 0;
    }
    if (smokes[0] && smokes[1]) {
      causeLinkEls[1].setAttribute("d", `M ${smokes[0].x} ${smokes[0].y} C ${smokes[0].x - 55} ${smokes[0].y + 40}, ${smokes[1].x + 40} ${smokes[1].y - 30}, ${smokes[1].x} ${smokes[1].y}`);
      causeLinkEls[1].style.opacity = 0.28;
    } else {
      causeLinkEls[1].style.opacity = 0;
    }
  }

  function classifyAgent(agentLike) {
    if (!agentLike) return "evacuee";
    const role = (agentLike.role || "").toLowerCase();
    if (role === "responder" || role === "security") return "responder";
    if (role === "victim" || agentLike.state === "blocked") return "injured";
    return "evacuee";
  }

  function renderFrame(playhead) {
    const { index, current, next, local, eased } = getWindow(playhead);
    const dominant = local < 0.5 ? current : next;
    const events = inferEvents(current, next);
    const visibilityValue = Math.round(lerp(current.visibility, next.visibility, eased));
    const riskValue = Math.round(lerp(current.risk, next.risk, eased));

    if (index !== lastPhaseIndex) {
      lastPhaseIndex = index;
      phaseMessages(current, next).forEach((message) => pushLog(message, playhead));
      if (index === 0 && playhead < 80 && logEntries.length === 0) pushLog("Simulation online. Monitoring evacuation routes.", 0);
    }

    timeEl.textContent = formatTime(playhead);
    liveTime.textContent = formatTime(playhead);
    riskEl.textContent = riskValue;
    visibilityEl.textContent = `${visibilityValue}%`;
    updateList(hazardItems, dominant.hazards || []);
    progressFill.style.width = `${(playhead / totalDuration) * 100}%`;
    renderVisibleEvents(current, next, local);
    renderDecisionBanner(current, next, local);

    const smokeState = {};
    smokeIds.forEach((id, smokeIndex) => {
      const element = smokeEls[id];
      const smoke = interpolateEntity(current.smokesById[id], next.smokesById[id], eased);
      if (!smoke || smoke.opacity < 0.02) {
        element.style.opacity = 0;
        element.setAttribute("transform", "translate(-200,-200) scale(0.01)");
        return;
      }
      const scaledOpacity = clamp(smoke.opacity * (0.75 + hazardScale * 0.6), 0, 0.92);
      const scaledScale = smoke.scale * (0.68 + hazardScale * 0.9);
      const drift = Math.sin((playhead / 240) + smokeIndex) * 4;
      smokeState[id] = { ...smoke, opacity: scaledOpacity, scale: scaledScale };
      element.style.opacity = scaledOpacity.toFixed(3);
      element.setAttribute("transform", `translate(${smoke.x + drift}, ${smoke.y - drift * 0.4}) scale(${scaledScale.toFixed(3)})`);
      const label = element.querySelector("text");
      label.textContent = scaledOpacity > 0.18 ? "Low Visibility" : "";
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
      const scaledOpacity = clamp((fire.opacity || 1) * (0.82 + hazardScale * 0.36), 0, 1);
      const scaledScale = fire.scale * (0.72 + hazardScale * 0.72) * (1 + Math.sin((playhead / 150) + fireIndex) * 0.05);
      fireState[id] = { ...fire, opacity: scaledOpacity, scale: scaledScale };
      element.style.opacity = scaledOpacity.toFixed(3);
      element.setAttribute("transform", `translate(${fire.x}, ${fire.y}) scale(${scaledScale.toFixed(3)})`);
      const label = element.querySelector("text");
      label.textContent = "Fire Zone";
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
      const label = element.querySelector("text");
      rect.setAttribute("width", obstacle.w);
      rect.setAttribute("height", obstacle.h);
      rect.setAttribute("rx", obstacle.kind === "spill" ? 18 : 10);
      rect.setAttribute("class", `sim-obstacle ${obstacle.kind}`);
      detail.setAttribute("width", Math.max(14, obstacle.w * 0.44));
      detail.setAttribute("height", Math.max(6, obstacle.h * 0.18));
      detail.setAttribute("x", Math.max(6, obstacle.w * 0.18));
      detail.setAttribute("y", Math.max(6, obstacle.h * 0.28));
      detail.setAttribute("class", `sim-obstacle-detail ${obstacle.kind}`);
      detail.style.opacity = obstacle.kind === "spill" ? 0 : 1;
      if (obstacle.kind !== "spill") {
        detail.setAttribute("fill", obstacle.kind === "barrier" ? "rgba(20,24,31,0.28)" : "rgba(20,24,31,0.22)");
      }
      label.setAttribute("x", obstacle.w / 2);
      label.textContent = obstacle.label || (obstacle.kind === "barrier" ? "Blocked" : "Obstacle");
    });

    const activeSmokes = Object.values(smokeState);
    const activeFires = Object.values(fireState);
    const solidObstacles = activeSolidObstacles(current, next, eased);
    drawCauseLinks(activeFires, activeSmokes);

    routeIds.forEach((id) => {
      const element = routeEls[id];
      const currentRoute = current.routesById[id];
      const nextRoute = next.routesById[id];
      if (!currentRoute && !nextRoute) {
        element.style.opacity = 0;
        return;
      }
      const routePoints = interpolatePoints(currentRoute?.points, nextRoute?.points, currentRoute && nextRoute ? eased : smoothstep(0.16, 0.62, local));
      const length = Math.max(1, polylineLength(routePoints));
      const blocked = Boolean((currentRoute?.blocked && local < 0.54) || nextRoute?.blocked);
      const opacity = lerp(currentRoute?.opacity ?? (currentRoute ? 1 : 0), nextRoute?.opacity ?? (nextRoute ? 1 : 0), eased);
      const color = mixColor(currentRoute?.color || nextRoute?.color || "#58D1B8", nextRoute?.color || currentRoute?.color || "#58D1B8", eased);
      const highlighted = !blocked && ((id.includes("reroute") && events.includes("Reroute Triggered")) || id === "reroute");
      const reveal = !currentRoute && nextRoute ? smoothstep(0.18, 0.72, local) : currentRoute?.blocked && nextRoute && !nextRoute.blocked ? smoothstep(0.32, 0.82, local) : 1;
      element.style.opacity = opacity.toFixed(3);
      element.setAttribute("points", routePoints.map((point) => `${point[0].toFixed(1)},${point[1].toFixed(1)}`).join(" "));
      element.setAttribute("stroke", color);
      element.classList.toggle("blocked", blocked);
      element.style.strokeWidth = blocked ? "14" : highlighted ? "14" : "12";
      if (reveal < 0.995) {
        element.style.strokeDasharray = `${length}`;
        element.style.strokeDashoffset = `${(length * (1 - reveal)).toFixed(2)}`;
      } else if (blocked) {
        element.style.strokeDasharray = "18 12";
        element.style.strokeDashoffset = `${(-playhead / 55).toFixed(2)}`;
      } else {
        element.style.strokeDasharray = highlighted ? "26 14" : "none";
        element.style.strokeDashoffset = highlighted ? `${(-playhead / 48).toFixed(2)}` : "0";
      }
    });

    const decisionPause = events.includes("Path Blocked") ? 0.22 : 0;
    const agentSnapshots = [];
    agentIds.forEach((id) => {
      const currentAgent = current.agentsById[id];
      const nextAgent = next.agentsById[id];
      if (!currentAgent && !nextAgent) {
        agentEls[id].style.opacity = 0;
        agentEls[id].setAttribute("transform", "translate(-200,-200)");
        delete agentMotionState[id];
        delete agentRouteMemory[id];
        return;
      }
      const currentAgentLike = currentAgent || nextAgent;
      const nextAgentLike = nextAgent || currentAgent;
      const previousMotion = agentMotionState[id];
      const lockedRouteId = agentRouteMemory[id]?.routeId || previousMotion?.routeId || null;
      const visualReference = previousMotion
        ? { x: previousMotion.x, y: previousMotion.y }
        : { x: currentAgentLike.x, y: currentAgentLike.y };
      const smokeAtCurrent = smokePenalty(currentAgentLike, activeSmokes);
      const smokeAtNext = smokePenalty(nextAgentLike, activeSmokes);
      const fireAtCurrent = firePenalty(currentAgentLike, activeFires);
      const fireAtNext = firePenalty(nextAgentLike, activeFires);
      const smokeImpact = Math.max(smokeAtCurrent, smokeAtNext);
      const fireImpact = Math.max(fireAtCurrent, fireAtNext);
      const stateNow = currentAgent?.state || nextAgent?.state || "moving";
      const stateNext = nextAgent?.state || currentAgent?.state || "moving";
      const state = local < 0.55 ? stateNow : stateNext;
      const roleClass = classifyAgent(local < 0.5 ? currentAgentLike : nextAgentLike);
      const reroutePreferred = events.includes("Reroute Triggered") || stateNext === "rerouted" || stateNow === "rerouted";

      const currentChoice = chooseRouteForAgent(current, visualReference, false, true, lockedRouteId);
      const nextChoice = chooseRouteForAgent(next, nextAgentLike, reroutePreferred, stateNext === "blocked", lockedRouteId);
      let routeBefore = currentChoice?.route || nextChoice?.route || (current.routes || [])[0] || (next.routes || [])[0] || null;
      let routeAfter = nextChoice?.route || routeBefore;
      if (stateNext === "blocked" && currentChoice?.route) {
        routeAfter = currentChoice.route;
      }

      const beforeProjection = routeBefore
        ? (currentChoice?.route?.id === routeBefore.id ? currentChoice.projection : projectPointToPolyline(routeBefore.points, currentAgentLike))
        : null;
      const afterProjection = routeAfter
        ? (nextChoice?.route?.id === routeAfter.id ? nextChoice.projection : projectPointToPolyline(routeAfter.points, nextAgentLike))
        : beforeProjection;

      let progressBefore = beforeProjection?.progress ?? 0;
      let progressAfter = afterProjection?.progress ?? progressBefore;
      if (routeBefore && routeBefore.blocked) {
        progressBefore = Math.min(progressBefore, blockageProgress(routeBefore, current));
      }
      if (routeAfter && (routeAfter.blocked || stateNext === "blocked")) {
        progressAfter = Math.min(progressAfter, blockageProgress(routeAfter, next));
      }

      progressBefore = clamp(progressBefore + longitudinalBiasForAgent(id), 0.02, 0.98);
      progressAfter = clamp(progressAfter + longitudinalBiasForAgent(id), 0.02, stateNext === "evacuated" ? 1.0 : 0.98);

      let motionLocal = local;
      if (decisionPause > 0 && routeBefore && routeAfter && routeBefore.id !== routeAfter.id) {
        if (local < decisionPause) {
          motionLocal = 0;
        } else {
          motionLocal = clamp((local - decisionPause) / (1 - decisionPause));
        }
      }
      const smokeSlow = clamp(1 - smokeImpact * (0.45 + hazardScale * 0.25), 0.38, 1);
      const motionT = easeInOut(motionLocal * smokeSlow);

      let activeRoute = routeAfter || routeBefore;
      let progress = lerp(progressBefore, progressAfter, motionT);
      if (routeBefore && routeAfter && routeBefore.id !== routeAfter.id) {
        if (local < decisionPause) {
          activeRoute = routeBefore;
          progress = progressBefore;
        } else {
          activeRoute = routeAfter;
          const entryProjection = projectPointToPolyline(routeAfter.points, visualReference);
          const entryProgress = clamp(entryProjection.progress + longitudinalBiasForAgent(id), 0.02, 0.94);
          progress = lerp(entryProgress, progressAfter, motionT);
        }
      }

      const routePoint = activeRoute
        ? pointAtProgress(activeRoute.points, progress)
        : {
            x: lerp(currentAgentLike.x, nextAgentLike.x, motionT),
            y: lerp(currentAgentLike.y, nextAgentLike.y, motionT),
            nx: 0,
            ny: 1,
          };
      const laneOffset = laneOffsetForAgent(id, roleClass);
      const point = {
        id,
        x: routePoint.x + (routePoint.nx || 0) * laneOffset,
        y: routePoint.y + (routePoint.ny || 1) * laneOffset,
        opacity: lerp(currentAgent ? 1 : 0, nextAgent ? 1 : 0, eased),
        color: (local < 0.5 ? currentAgentLike : nextAgentLike).color,
        state,
        role: (local < 0.5 ? currentAgentLike : nextAgentLike).role,
        roleClass,
        smokeImpact,
        fireImpact,
        routeId: activeRoute?.id || null,
      };
      solidObstacles.forEach((obstacle) => pointOutsideRect(point, obstacle));
      activeFires.forEach((fire) => repelFromFire(point, fire));
      if (previousMotion) {
        const stepScale = Math.max(lastDeltaMs / 16, 0.65);
        const maxStep = (point.state === "blocked" ? 1.8 : 6.6 * clamp(1 - point.smokeImpact * 0.5 - point.fireImpact * 0.28, 0.34, 1)) * stepScale;
        const dx = point.x - previousMotion.x;
        const dy = point.y - previousMotion.y;
        const distance = Math.hypot(dx, dy);
        if (distance > maxStep) {
          point.x = previousMotion.x + (dx / distance) * maxStep;
          point.y = previousMotion.y + (dy / distance) * maxStep;
        }
        const settle = point.state === "blocked" ? 0.28 : clamp(0.46 - point.smokeImpact * 0.18, 0.18, 0.46);
        point.x = lerp(previousMotion.x, point.x, settle);
        point.y = lerp(previousMotion.y, point.y, settle);
      }
      const moveDx = previousMotion ? point.x - previousMotion.x : (routePoint.tx || 1);
      const moveDy = previousMotion ? point.y - previousMotion.y : (routePoint.ty || 0);
      const movement = Math.hypot(moveDx, moveDy);
      point.heading = movement > 0.001 ? (Math.atan2(moveDy, moveDx) * 180) / Math.PI : (Math.atan2(routePoint.ty || 0, routePoint.tx || 1) * 180) / Math.PI;
      point.motionEnergy = clamp(movement / 5.5, 0, 1);
      agentMotionState[id] = { x: point.x, y: point.y, routeId: point.routeId };
      agentRouteMemory[id] = { routeId: point.routeId };
      agentSnapshots.push(point);
    });
    agentSnapshots.forEach((point) => {
      const element = agentEls[point.id];
      const icon = element.querySelector(".sim-agent-symbol");
      const ring = element.querySelector(".sim-agent-ring");
      const vision = element.querySelector(".sim-agent-vision");
      const baseRadius = clamp(58 - point.smokeImpact * 34 - point.fireImpact * 12 - ((100 - visibilityValue) * 0.22), 16, 56);
      const walkPhase = (playhead / 135) + (agentIndexMap[point.id] || 0) * 0.85;
      const bob = Math.sin(walkPhase) * (point.state === "blocked" ? 0.3 : 1.6 * point.motionEnergy);
      element.style.opacity = point.opacity.toFixed(3);
      element.setAttribute("transform", `translate(${point.x.toFixed(1)}, ${point.y.toFixed(1)})`);
      icon.setAttribute("class", `sim-agent-symbol ${point.roleClass}`);
      icon.setAttribute("transform", `translate(0 ${bob.toFixed(1)}) rotate(${point.heading.toFixed(1)})`);
      ring.setAttribute("stroke", point.state === "blocked" ? "rgba(245, 140, 123, 0.9)" : point.state === "rerouted" ? "rgba(255, 211, 142, 0.88)" : point.smokeImpact > 0.12 ? "rgba(198, 208, 220, 0.54)" : "rgba(255,255,255,0.24)");
      vision.setAttribute("r", `${baseRadius.toFixed(1)}`);
      vision.setAttribute("fill", `rgba(232, 240, 248, ${(0.07 - point.smokeImpact * 0.03).toFixed(3)})`);
      vision.setAttribute("stroke", `rgba(232, 240, 248, ${(0.18 - point.smokeImpact * 0.08).toFixed(3)})`);
    });

    const flashStrength = events.includes("Path Blocked") ? (1 - smoothstep(0.02, 0.26, local)) * 0.22 : 0;
    alertFlash.setAttribute("opacity", `${flashStrength.toFixed(3)}`);
    visibilityOverlay.setAttribute("opacity", `${clamp(0.06 + ((100 - visibilityValue) / 100) * 0.48 + hazardScale * 0.08, 0, 0.72).toFixed(3)}`);

    const labelSource = (next.labels || []).filter((label) => /Reroute|Path|Hazard|Blocked/i.test(label.text)).length
      ? next.labels
      : current.labels || [];
    labelEls.forEach((element, index) => {
      const label = labelSource[index];
      if (!label || !/Reroute|Path|Hazard|Blocked/i.test(label.text)) {
        element.style.opacity = 0;
        return;
      }
      element.style.opacity = 1;
      element.setAttribute("x", label.x);
      element.setAttribute("y", label.y);
      element.setAttribute("fill", label.color || "#EAEFF5");
      element.textContent = label.text;
      element.setAttribute("class", "sim-map-label sim-zone-tag");
    });
  }

  playButton.addEventListener("click", () => {
    isPlaying = !isPlaying;
    setPlayState();
    lastTick = null;
  });

  rangeInput.addEventListener("input", (event) => {
    hazardScale = Number.parseInt(event.target.value, 10) / 100;
    intensityText.textContent = `${event.target.value}%`;
    pushLog(`Hazard intensity adjusted to ${event.target.value}%.`, playheadMs);
  });

  function tick(now) {
    if (lastTick === null) lastTick = now;
    const delta = now - lastTick;
    lastTick = now;
    lastDeltaMs = delta;
    if (isPlaying) {
      playheadMs += delta;
      if (playheadMs >= totalDuration) {
        playheadMs = 0;
        lastPhaseIndex = -1;
        logEntries = [];
        agentMotionState = {};
        agentRouteMemory = {};
        pushLog("Simulation online. Monitoring evacuation routes.", 0);
      }
    }
    renderFrame(playheadMs);
    requestAnimationFrame(tick);
  }

  pushLog("Simulation online. Monitoring evacuation routes.", 0);
  setPlayState();
  renderFrame(playheadMs);
  requestAnimationFrame(tick);
</script>
"""

    return (
        template.replace("__SIMULATION_DATA__", json.dumps(payload))
        .replace("__PLAYER_TITLE__", html.escape(player_title))
        .replace("__SPEC_TITLE__", html.escape(spec_title))
        .replace("__MODE__", html.escape(payload.get("mode", "Baseline")))
        .replace("__NARRATIVE__", html.escape(narrative))
        .replace("__SEGMENT_MS__", str(segment_ms))
        .replace("__DEFAULT_INTENSITY__", str(default_intensity))
        .replace("__AUTOPLAY__", "true" if autoplay else "false")
    )
