from __future__ import annotations

from typing import Sequence

from autosim_agent.utils.schemas import ScenarioSpec, StoryboardFrame


def _agent(agent_id: str, x: int, y: int, *, role: str = "evacuee", state: str = "moving", color: str = "#E7EEF7") -> dict:
    return {"id": agent_id, "x": x, "y": y, "role": role, "state": state, "color": color}


def _fire(fire_id: str, x: int, y: int, scale: float, opacity: float = 1.0) -> dict:
    return {"id": fire_id, "x": x, "y": y, "scale": scale, "opacity": opacity}


def _smoke(smoke_id: str, x: int, y: int, scale: float, opacity: float) -> dict:
    return {"id": smoke_id, "x": x, "y": y, "scale": scale, "opacity": opacity}


def _obstacle(
    obstacle_id: str,
    kind: str,
    x: int,
    y: int,
    w: int,
    h: int,
    *,
    opacity: float = 1.0,
    label: str = "",
) -> dict:
    return {
        "id": obstacle_id,
        "kind": kind,
        "x": x,
        "y": y,
        "w": w,
        "h": h,
        "opacity": opacity,
        "label": label,
    }


def _route(route_id: str, points: list[list[int]], color: str, *, label: str = "", blocked: bool = False, opacity: float = 1.0) -> dict:
    return {
        "id": route_id,
        "points": points,
        "color": color,
        "label": label,
        "blocked": blocked,
        "opacity": opacity,
    }


def _label(text: str, x: int, y: int, *, color: str = "#EAEFF5") -> dict:
    return {"text": text, "x": x, "y": y, "color": color}


def _step(
    timecode: str,
    *,
    hazards: list[str],
    blocked: str,
    rerouted: int,
    visibility: int,
    risk: int,
    agents: list[dict],
    fires: list[dict],
    smokes: list[dict],
    obstacles: list[dict],
    routes: list[dict],
    labels: list[dict],
    events: list[str] | None = None,
) -> dict:
    return {
        "timecode": timecode,
        "hazards": hazards,
        "blocked": blocked,
        "rerouted": rerouted,
        "visibility": visibility,
        "risk": risk,
        "agents": agents,
        "fires": fires,
        "smokes": smokes,
        "obstacles": obstacles,
        "routes": routes,
        "labels": labels,
        "events": events or [],
    }


def build_simulation_payload(spec: ScenarioSpec, frames: Sequence[StoryboardFrame], player_title: str) -> dict:
    stress = len(spec.version_notes) > 2 or "Version 2" in player_title or "Improved" in player_title
    timecodes = [frame.timecode or f"00:{idx * 10:02d}" for idx, frame in enumerate(frames[:5])]
    while len(timecodes) < 5:
        timecodes.append(f"00:{len(timecodes) * 10:02d}")

    if spec.scenario_key == "warehouse_fire":
        return _warehouse_payload(spec, timecodes, stress)
    if spec.scenario_key == "car_accident_night":
        return _car_payload(spec, timecodes, stress)
    return _public_payload(spec, timecodes, stress)


def _warehouse_payload(spec: ScenarioSpec, timecodes: list[str], stress: bool) -> dict:
    shelves = [
        {"x": 150, "y": 120, "w": 105, "h": 130},
        {"x": 150, "y": 330, "w": 105, "h": 130},
        {"x": 340, "y": 120, "w": 105, "h": 130},
        {"x": 340, "y": 330, "w": 105, "h": 130},
        {"x": 605, "y": 120, "w": 105, "h": 130},
        {"x": 605, "y": 330, "w": 105, "h": 130},
    ]
    exits = [
        {"id": "A", "label": "Exit A", "x": 928, "y": 250, "w": 42, "h": 92},
        {"id": "B", "label": "Exit B", "x": 472, "y": 575, "w": 86, "h": 24},
    ]

    if not stress:
        steps = [
            _step(
                timecodes[0],
                hazards=["Fire Zone A", "Light smoke"],
                blocked="None",
                rerouted=0,
                visibility=86,
                risk=34,
                agents=[
                    _agent("a1", 120, 285),
                    _agent("a2", 155, 320),
                    _agent("a3", 120, 360),
                    _agent("a4", 102, 250),
                    _agent("a5", 188, 285),
                ],
                fires=[_fire("f1", 795, 170, 0.72)],
                smokes=[_smoke("s1", 820, 145, 0.85, 0.16)],
                obstacles=[
                    _obstacle("forklift", "forklift", 735, 445, 95, 55, opacity=0.0),
                    _obstacle("barrier", "barrier", 790, 280, 150, 40, opacity=0.0),
                    _obstacle("debris", "debris", 742, 350, 60, 36, opacity=0.0),
                ],
                routes=[
                    _route("primary", [[120, 300], [520, 300], [860, 300], [948, 296]], "#58D1B8", label="Exit A"),
                ],
                labels=[_label("Exit A", 922, 240), _label("Exit B", 470, 570), _label("Fire Zone", 760, 120)],
            ),
            _step(
                timecodes[1],
                hazards=["Fire Zone A", "Smoke increasing", "East corridor blocked"],
                blocked="East corridor",
                rerouted=2,
                visibility=70,
                risk=54,
                agents=[
                    _agent("a1", 232, 288),
                    _agent("a2", 270, 322),
                    _agent("a3", 238, 360),
                    _agent("a4", 228, 252),
                    _agent("a5", 302, 286),
                ],
                fires=[_fire("f1", 800, 172, 0.98)],
                smokes=[_smoke("s1", 806, 148, 1.22, 0.26)],
                obstacles=[
                    _obstacle("forklift", "forklift", 735, 445, 95, 55, opacity=0.22),
                    _obstacle("barrier", "barrier", 788, 280, 158, 44, opacity=1.0, label="Blocked"),
                    _obstacle("debris", "debris", 742, 350, 60, 36, opacity=0.18),
                ],
                routes=[
                    _route("primary", [[120, 300], [520, 300], [860, 300], [948, 296]], "#FF7D62", label="Blocked", blocked=True),
                    _route("reroute", [[232, 300], [520, 300], [520, 520], [515, 586]], "#F5B74D", label="Exit B"),
                ],
                labels=[
                    _label("Exit A", 922, 240),
                    _label("Exit B", 470, 570),
                    _label("Path Blocked", 778, 266, color="#FF7D62"),
                    _label("Reroute Triggered", 620, 255, color="#F5B74D"),
                ],
                events=["Path Blocked", "Reroute Triggered"],
            ),
            _step(
                timecodes[2],
                hazards=["Fire Zone A", "Smoke plume", "Reroute active"],
                blocked="East corridor",
                rerouted=3,
                visibility=61,
                risk=60,
                agents=[
                    _agent("a1", 360, 305),
                    _agent("a2", 418, 336),
                    _agent("a3", 392, 370),
                    _agent("a4", 438, 270),
                    _agent("a5", 500, 304),
                ],
                fires=[_fire("f1", 800, 174, 1.08)],
                smokes=[_smoke("s1", 782, 152, 1.5, 0.34), _smoke("s2", 688, 220, 0.95, 0.14)],
                obstacles=[
                    _obstacle("forklift", "forklift", 726, 438, 104, 58, opacity=0.74),
                    _obstacle("barrier", "barrier", 788, 280, 158, 44, opacity=1.0, label="Blocked"),
                    _obstacle("debris", "debris", 742, 350, 60, 36, opacity=0.38),
                ],
                routes=[
                    _route("primary", [[360, 300], [520, 300], [860, 300], [948, 296]], "#FF7D62", blocked=True, label="Blocked", opacity=0.62),
                    _route("reroute", [[360, 305], [520, 305], [520, 520], [515, 586]], "#F5B74D", label="Exit B"),
                ],
                labels=[
                    _label("Exit A", 922, 240),
                    _label("Exit B", 470, 570),
                    _label("Smoke Density", 670, 94),
                    _label("Reroute Triggered", 618, 250, color="#F5B74D"),
                ],
                events=["Reroute Triggered"],
            ),
            _step(
                timecodes[3],
                hazards=["Fire Zone A", "Dense smoke", "Forklift bottleneck"],
                blocked="East corridor",
                rerouted=3,
                visibility=56,
                risk=68,
                agents=[
                    _agent("a1", 498, 360),
                    _agent("a2", 520, 405),
                    _agent("a3", 510, 470),
                    _agent("a4", 720, 255),
                    _agent("a5", 865, 285),
                ],
                fires=[_fire("f1", 802, 176, 1.22)],
                smokes=[_smoke("s1", 760, 155, 1.72, 0.42), _smoke("s2", 660, 230, 1.15, 0.2)],
                obstacles=[
                    _obstacle("forklift", "forklift", 705, 430, 120, 60, opacity=1.0),
                    _obstacle("barrier", "barrier", 790, 280, 150, 40, opacity=1.0, label="Blocked"),
                    _obstacle("debris", "debris", 738, 356, 78, 42, opacity=0.6),
                ],
                routes=[
                    _route("primary", [[640, 300], [860, 300], [948, 296]], "#FF7D62", label="Blocked", blocked=True, opacity=0.38),
                    _route("reroute", [[490, 360], [520, 360], [520, 520], [515, 586]], "#F5B74D", label="Exit B"),
                ],
                labels=[_label("Exit A", 922, 240), _label("Exit B", 470, 570), _label("Smoke Density", 648, 94)],
            ),
            _step(
                timecodes[4],
                hazards=["Fire Zone A", "Dense smoke", "Blocked Exit A approach"],
                blocked="Exit A approach",
                rerouted=3,
                visibility=49,
                risk=74,
                agents=[
                    _agent("a1", 515, 520, state="rerouted", color="#FFD38E"),
                    _agent("a2", 520, 550, state="rerouted", color="#FFD38E"),
                    _agent("a3", 550, 570, state="rerouted", color="#FFD38E"),
                    _agent("a4", 862, 250),
                    _agent("a5", 940, 290, state="evacuated", color="#7AF0C7"),
                ],
                fires=[_fire("f1", 806, 178, 1.36)],
                smokes=[_smoke("s1", 748, 160, 1.98, 0.5), _smoke("s2", 620, 240, 1.3, 0.24)],
                obstacles=[
                    _obstacle("forklift", "forklift", 705, 430, 120, 60, opacity=1.0),
                    _obstacle("barrier", "barrier", 815, 240, 136, 44, opacity=1.0, label="Exit A blocked"),
                    _obstacle("debris", "debris", 735, 354, 88, 46, opacity=0.7),
                ],
                routes=[
                    _route("primary", [[730, 300], [860, 300], [948, 296]], "#FF7D62", label="Blocked", blocked=True, opacity=0.28),
                    _route("reroute", [[140, 300], [520, 300], [520, 520], [515, 586]], "#F5B74D", label="Exit B"),
                ],
                labels=[
                    _label("Exit A", 922, 240),
                    _label("Exit B", 470, 570),
                    _label("Reroute Triggered", 680, 250, color="#F5B74D"),
                ],
                events=["Reroute Triggered"],
            ),
        ]
    else:
        steps = [
            _step(
                timecodes[0],
                hazards=["Fire Zone A", "Pre-existing smoke", "Crowd buildup"],
                blocked="None",
                rerouted=0,
                visibility=78,
                risk=45,
                agents=[
                    _agent("a1", 120, 285),
                    _agent("a2", 150, 320),
                    _agent("a3", 118, 358),
                    _agent("a4", 100, 248),
                    _agent("a5", 185, 284),
                    _agent("a6", 250, 310),
                    _agent("a7", 285, 350),
                    _agent("a8", 230, 250),
                ],
                fires=[_fire("f1", 800, 170, 0.95)],
                smokes=[_smoke("s1", 790, 150, 1.22, 0.24), _smoke("s2", 660, 205, 0.8, 0.1)],
                obstacles=[
                    _obstacle("forklift", "forklift", 728, 436, 105, 58, opacity=0.25),
                    _obstacle("barrier", "barrier", 790, 280, 150, 40, opacity=0.0),
                    _obstacle("debris", "debris", 742, 350, 70, 40, opacity=0.16),
                    _obstacle("secondary", "barrier", 520, 500, 110, 34, opacity=0.0),
                ],
                routes=[
                    _route("primary", [[120, 300], [520, 300], [860, 300], [948, 296]], "#58D1B8", label="Exit A"),
                ],
                labels=[_label("Exit A", 922, 240), _label("Exit B", 470, 570), _label("Fire Zone", 760, 122)],
            ),
            _step(
                timecodes[1],
                hazards=["Fire Zone A", "Smoke plume", "Exit A corridor blocked"],
                blocked="Exit A corridor",
                rerouted=4,
                visibility=60,
                risk=66,
                agents=[
                    _agent("a1", 220, 286),
                    _agent("a2", 255, 320),
                    _agent("a3", 218, 360),
                    _agent("a4", 208, 248),
                    _agent("a5", 288, 284),
                    _agent("a6", 340, 310),
                    _agent("a7", 374, 350),
                    _agent("a8", 318, 250),
                ],
                fires=[_fire("f1", 806, 174, 1.18)],
                smokes=[_smoke("s1", 754, 154, 1.82, 0.4), _smoke("s2", 652, 212, 1.05, 0.2)],
                obstacles=[
                    _obstacle("forklift", "forklift", 712, 426, 118, 62, opacity=0.82),
                    _obstacle("barrier", "barrier", 790, 278, 162, 46, opacity=1.0),
                    _obstacle("debris", "debris", 742, 350, 80, 44, opacity=0.3),
                    _obstacle("secondary", "barrier", 520, 500, 110, 34, opacity=0.0),
                ],
                routes=[
                    _route("primary", [[120, 300], [520, 300], [860, 300], [948, 296]], "#FF7D62", label="Blocked", blocked=True),
                    _route("reroute1", [[220, 300], [520, 300], [520, 520], [515, 586]], "#F5B74D", label="Exit B"),
                ],
                labels=[
                    _label("Exit A", 922, 240),
                    _label("Exit B", 470, 570),
                    _label("Path Blocked", 792, 266, color="#FF7D62"),
                    _label("Reroute Triggered", 618, 250, color="#F5B74D"),
                ],
                events=["Path Blocked", "Reroute Triggered"],
            ),
            _step(
                timecodes[2],
                hazards=["Fire Zone A", "Fire Zone B", "Explosion plume", "Lower corridor blocked"],
                blocked="Exit A corridor + lower corridor",
                rerouted=6,
                visibility=42,
                risk=82,
                agents=[
                    _agent("a1", 318, 300, state="rerouted", color="#FFD38E"),
                    _agent("a2", 350, 334, state="rerouted", color="#FFD38E"),
                    _agent("a3", 310, 374, state="rerouted", color="#FFD38E"),
                    _agent("a4", 300, 270, state="rerouted", color="#FFD38E"),
                    _agent("a5", 390, 304, state="rerouted", color="#FFD38E"),
                    _agent("a6", 430, 354, state="rerouted", color="#FFD38E"),
                    _agent("a7", 500, 392, state="blocked", color="#F9A17A"),
                    _agent("a8", 448, 280, state="blocked", color="#F9A17A"),
                ],
                fires=[_fire("f1", 808, 178, 1.36), _fire("f2", 612, 472, 0.92, 0.9)],
                smokes=[_smoke("s1", 720, 160, 2.25, 0.56), _smoke("s2", 610, 418, 1.45, 0.36)],
                obstacles=[
                    _obstacle("forklift", "forklift", 705, 420, 120, 64, opacity=1.0),
                    _obstacle("barrier", "barrier", 810, 245, 148, 44, opacity=1.0),
                    _obstacle("debris", "debris", 732, 350, 90, 46, opacity=0.58),
                    _obstacle("secondary", "barrier", 498, 496, 148, 40, opacity=1.0),
                ],
                routes=[
                    _route("primary", [[318, 300], [520, 300], [860, 300], [948, 296]], "#FF7D62", label="Blocked", blocked=True),
                    _route("reroute1", [[318, 300], [520, 300], [520, 520], [515, 586]], "#FF7D62", label="Blocked", blocked=True, opacity=0.92),
                    _route("reroute2", [[318, 300], [300, 300], [300, 560], [515, 586]], "#F5B74D", label="Exit B", opacity=0.95),
                ],
                labels=[
                    _label("Exit A", 922, 240),
                    _label("Exit B", 470, 570),
                    _label("Path Blocked", 504, 484, color="#FF7D62"),
                    _label("New Hazard Detected", 542, 448, color="#FF9C73"),
                    _label("Reroute Triggered", 286, 280, color="#F5B74D"),
                ],
                events=["New Hazard Detected", "Path Blocked", "Reroute Triggered"],
            ),
            _step(
                timecodes[3],
                hazards=["Fire Zone A", "Fire Zone B", "Dense smoke", "Forklift obstruction"],
                blocked="Exit A + east aisle",
                rerouted=6,
                visibility=34,
                risk=88,
                agents=[
                    _agent("a1", 470, 340, state="rerouted", color="#FFD38E"),
                    _agent("a2", 500, 386, state="rerouted", color="#FFD38E"),
                    _agent("a3", 520, 440, state="rerouted", color="#FFD38E"),
                    _agent("a4", 430, 300),
                    _agent("a5", 520, 330, state="rerouted", color="#FFD38E"),
                    _agent("a6", 520, 470, state="rerouted", color="#FFD38E"),
                    _agent("a7", 700, 420, state="blocked", color="#F9A17A"),
                    _agent("a8", 850, 312, state="blocked", color="#F9A17A"),
                ],
                fires=[_fire("f1", 812, 184, 1.52), _fire("f2", 708, 390, 1.0, 0.92)],
                smokes=[_smoke("s1", 706, 162, 2.5, 0.62), _smoke("s2", 612, 228, 1.82, 0.42)],
                obstacles=[
                    _obstacle("forklift", "forklift", 690, 414, 132, 68, opacity=1.0),
                    _obstacle("barrier", "barrier", 810, 245, 148, 44, opacity=1.0),
                    _obstacle("debris", "debris", 728, 346, 106, 54, opacity=0.82),
                    _obstacle("secondary", "barrier", 505, 495, 145, 38, opacity=1.0),
                ],
                routes=[
                    _route("primary", [[500, 330], [520, 330], [860, 300], [948, 296]], "#FF7D62", label="Blocked", blocked=True, opacity=0.82),
                    _route("reroute1", [[470, 340], [520, 340], [520, 520], [515, 586]], "#FF7D62", label="Blocked", blocked=True, opacity=0.54),
                    _route("reroute2", [[470, 340], [300, 340], [300, 560], [515, 586]], "#F5B74D", label="Exit B", opacity=0.96),
                ],
                labels=[
                    _label("Exit A", 922, 240),
                    _label("Exit B", 470, 570),
                    _label("Smoke Density", 602, 88),
                    _label("Reroute Triggered", 292, 320, color="#F5B74D"),
                ],
                events=["Reroute Triggered"],
            ),
            _step(
                timecodes[4],
                hazards=["Fire spread", "Dense smoke", "Debris field", "Exit A closed"],
                blocked="East aisle + Exit A",
                rerouted=7,
                visibility=24,
                risk=95,
                agents=[
                    _agent("a1", 505, 520, state="evacuated", color="#7AF0C7"),
                    _agent("a2", 525, 548, state="evacuated", color="#7AF0C7"),
                    _agent("a3", 548, 570, state="evacuated", color="#7AF0C7"),
                    _agent("a4", 515, 500, state="rerouted", color="#FFD38E"),
                    _agent("a5", 548, 530, state="rerouted", color="#FFD38E"),
                    _agent("a6", 520, 570, state="evacuated", color="#7AF0C7"),
                    _agent("a7", 820, 410, state="blocked", color="#F58C7B"),
                    _agent("a8", 875, 320, state="blocked", color="#F58C7B"),
                ],
                fires=[_fire("f1", 816, 188, 1.7), _fire("f2", 714, 388, 1.18, 0.98)],
                smokes=[_smoke("s1", 690, 170, 2.95, 0.72), _smoke("s2", 590, 236, 2.25, 0.52)],
                obstacles=[
                    _obstacle("forklift", "forklift", 690, 414, 132, 68, opacity=1.0),
                    _obstacle("barrier", "barrier", 810, 245, 148, 44, opacity=1.0),
                    _obstacle("debris", "debris", 722, 342, 118, 58, opacity=1.0),
                    _obstacle("secondary", "barrier", 505, 495, 145, 38, opacity=1.0),
                ],
                routes=[
                    _route("primary", [[580, 330], [860, 300], [948, 296]], "#FF7D62", blocked=True, label="Closed", opacity=0.86),
                    _route("reroute1", [[220, 300], [520, 300], [520, 520], [515, 586]], "#FF7D62", label="Blocked", blocked=True, opacity=0.42),
                    _route("reroute2", [[420, 500], [300, 500], [300, 560], [515, 586]], "#F5B74D", label="Exit B", opacity=1.0),
                ],
                labels=[
                    _label("Exit A", 922, 240),
                    _label("Exit B", 470, 570),
                    _label("Path Blocked", 828, 236, color="#FF7D62"),
                    _label("Reroute Triggered", 660, 250, color="#F5B74D"),
                ],
                events=["Path Blocked", "Reroute Triggered"],
            ),
        ]

    return {
        "scenario": spec.scenario_key,
        "title": spec.title,
        "mode": "Stress-Tested" if stress else "Baseline",
        "map": {
            "width": 1000,
            "height": 620,
            "layout": "warehouse",
            "shelves": shelves,
            "exits": exits,
        },
        "steps": steps,
    }


def _car_payload(spec: ScenarioSpec, timecodes: list[str], stress: bool) -> dict:
    blocks = [
        {"x": 0, "y": 0, "w": 1000, "h": 620, "kind": "road_bg"},
    ]
    exits = [
        {"id": "Safe Lane", "label": "Safe Lane", "x": 920, "y": 145, "w": 50, "h": 90},
        {"id": "EMS", "label": "EMS", "x": 40, "y": 485, "w": 70, "h": 70},
    ]

    if not stress:
        steps = [
            _step(
                timecodes[0],
                hazards=["Primary collision", "Fuel spill"],
                blocked="None",
                rerouted=0,
                visibility=82,
                risk=38,
                agents=[
                    _agent("a1", 170, 500, role="responder"),
                    _agent("a2", 240, 500, role="responder"),
                    _agent("a3", 270, 400, role="bystander"),
                    _agent("a4", 320, 420, role="victim", color="#FFD38E"),
                ],
                fires=[],
                smokes=[_smoke("s1", 530, 320, 1.0, 0.12)],
                obstacles=[
                    _obstacle("car1", "vehicle", 430, 250, 200, 110, opacity=1.0),
                    _obstacle("car2", "vehicle", 650, 300, 180, 100, opacity=0.0),
                    _obstacle("barrier", "barrier", 700, 420, 160, 38, opacity=0.0),
                ],
                routes=[_route("primary", [[120, 455], [380, 455], [520, 400], [730, 380], [905, 190]], "#58D1B8", label="Safe Lane")],
                labels=[_label("Safe Lane", 905, 135), _label("Fuel Spill", 540, 430)],
            ),
            _step(
                timecodes[1],
                hazards=["Fuel spill", "Glare"],
                blocked="None",
                rerouted=0,
                visibility=72,
                risk=48,
                agents=[
                    _agent("a1", 250, 470, role="responder"),
                    _agent("a2", 340, 458, role="responder"),
                    _agent("a3", 380, 400, role="bystander"),
                    _agent("a4", 450, 392, role="victim", color="#FFD38E"),
                ],
                fires=[_fire("f1", 565, 385, 0.65, 0.7)],
                smokes=[_smoke("s1", 550, 315, 1.35, 0.2)],
                obstacles=[
                    _obstacle("car1", "vehicle", 430, 250, 200, 110, opacity=1.0),
                    _obstacle("car2", "vehicle", 690, 275, 180, 100, opacity=0.4),
                    _obstacle("barrier", "barrier", 700, 420, 160, 38, opacity=0.0),
                ],
                routes=[_route("primary", [[240, 455], [420, 455], [590, 405], [770, 390], [905, 190]], "#58D1B8", label="Safe Lane")],
                labels=[_label("Safe Lane", 905, 135), _label("Fire Zone", 575, 338)],
            ),
            _step(
                timecodes[2],
                hazards=["Secondary impact", "Fire ignition", "Lane blocked"],
                blocked="Right lane",
                rerouted=2,
                visibility=58,
                risk=66,
                agents=[
                    _agent("a1", 360, 455, role="responder"),
                    _agent("a2", 450, 450, role="responder"),
                    _agent("a3", 530, 420, role="bystander"),
                    _agent("a4", 620, 430, role="victim", color="#FFD38E"),
                ],
                fires=[_fire("f1", 570, 380, 0.96)],
                smokes=[_smoke("s1", 525, 255, 1.72, 0.34)],
                obstacles=[
                    _obstacle("car1", "vehicle", 430, 250, 200, 110, opacity=1.0),
                    _obstacle("car2", "vehicle", 710, 260, 185, 105, opacity=1.0),
                    _obstacle("barrier", "barrier", 700, 420, 160, 38, opacity=1.0),
                ],
                routes=[
                    _route("primary", [[340, 455], [520, 455], [730, 415], [905, 190]], "#FF7D62", blocked=True),
                    _route("reroute", [[340, 455], [160, 455], [80, 520]], "#F5B74D", label="EMS"),
                ],
                labels=[_label("Safe Lane", 905, 135), _label("Reroute Triggered", 655, 392, color="#F5B74D")],
            ),
            _step(
                timecodes[3],
                hazards=["Fire", "Dense smoke", "Lane blocked"],
                blocked="Right lane",
                rerouted=3,
                visibility=48,
                risk=74,
                agents=[
                    _agent("a1", 250, 470, role="responder", color="#FFD38E"),
                    _agent("a2", 160, 500, role="responder", color="#FFD38E"),
                    _agent("a3", 610, 410, role="bystander"),
                    _agent("a4", 735, 430, role="victim", color="#FFD38E"),
                ],
                fires=[_fire("f1", 580, 372, 1.18)],
                smokes=[_smoke("s1", 520, 250, 2.0, 0.46)],
                obstacles=[
                    _obstacle("car1", "vehicle", 430, 250, 200, 110, opacity=1.0),
                    _obstacle("car2", "vehicle", 710, 260, 185, 105, opacity=1.0),
                    _obstacle("barrier", "barrier", 700, 420, 160, 38, opacity=1.0),
                ],
                routes=[
                    _route("primary", [[520, 455], [730, 415], [905, 190]], "#FF7D62", blocked=True, opacity=0.7),
                    _route("reroute", [[250, 470], [140, 470], [80, 520]], "#F5B74D", label="EMS"),
                ],
                labels=[_label("EMS", 30, 480), _label("Smoke Density", 450, 110)],
            ),
            _step(
                timecodes[4],
                hazards=["Fire", "Dense smoke", "Blocked lane", "Responder re-plan"],
                blocked="Right lane + approach",
                rerouted=3,
                visibility=42,
                risk=79,
                agents=[
                    _agent("a1", 90, 520, role="responder", color="#7AF0C7"),
                    _agent("a2", 80, 500, role="responder", color="#7AF0C7"),
                    _agent("a3", 700, 450, role="bystander"),
                    _agent("a4", 820, 435, role="victim", color="#F9A17A"),
                ],
                fires=[_fire("f1", 592, 368, 1.36)],
                smokes=[_smoke("s1", 500, 240, 2.25, 0.54)],
                obstacles=[
                    _obstacle("car1", "vehicle", 430, 250, 200, 110, opacity=1.0),
                    _obstacle("car2", "vehicle", 710, 260, 185, 105, opacity=1.0),
                    _obstacle("barrier", "barrier", 690, 420, 175, 40, opacity=1.0),
                ],
                routes=[
                    _route("primary", [[520, 455], [730, 415], [905, 190]], "#FF7D62", blocked=True, opacity=0.7),
                    _route("reroute", [[220, 470], [120, 470], [80, 520]], "#F5B74D", label="EMS"),
                ],
                labels=[_label("EMS", 30, 480), _label("Fire Zone", 612, 330)],
            ),
        ]
    else:
        steps = [
            _step(
                timecodes[0],
                hazards=["Primary collision", "Fuel spill", "Rain glare"],
                blocked="None",
                rerouted=0,
                visibility=74,
                risk=45,
                agents=[
                    _agent("a1", 150, 500, role="responder"),
                    _agent("a2", 220, 500, role="responder"),
                    _agent("a3", 280, 435, role="bystander"),
                    _agent("a4", 315, 400, role="victim", color="#FFD38E"),
                    _agent("a5", 360, 390, role="victim", color="#FFD38E"),
                    _agent("a6", 420, 520, role="responder"),
                ],
                fires=[_fire("f1", 570, 385, 0.86)],
                smokes=[_smoke("s1", 520, 270, 1.45, 0.28)],
                obstacles=[
                    _obstacle("car1", "vehicle", 430, 250, 200, 110, opacity=1.0),
                    _obstacle("car2", "vehicle", 695, 270, 185, 105, opacity=0.8),
                    _obstacle("barrier", "barrier", 690, 420, 175, 40, opacity=0.0),
                ],
                routes=[_route("primary", [[150, 455], [420, 455], [590, 405], [770, 390], [905, 190]], "#58D1B8", label="Safe Lane")],
                labels=[_label("Safe Lane", 905, 135), _label("Fire Zone", 585, 338)],
            ),
            _step(
                timecodes[1],
                hazards=["Secondary impact", "Fire", "Smoke plume"],
                blocked="Right lane",
                rerouted=2,
                visibility=60,
                risk=61,
                agents=[
                    _agent("a1", 280, 470, role="responder"),
                    _agent("a2", 350, 465, role="responder"),
                    _agent("a3", 430, 430, role="bystander"),
                    _agent("a4", 520, 405, role="victim", color="#FFD38E"),
                    _agent("a5", 580, 395, role="victim", color="#FFD38E"),
                    _agent("a6", 480, 520, role="responder"),
                ],
                fires=[_fire("f1", 580, 378, 1.18)],
                smokes=[_smoke("s1", 500, 250, 1.95, 0.42)],
                obstacles=[
                    _obstacle("car1", "vehicle", 430, 250, 200, 110, opacity=1.0),
                    _obstacle("car2", "vehicle", 700, 262, 185, 105, opacity=1.0),
                    _obstacle("barrier", "barrier", 690, 420, 175, 40, opacity=0.6),
                ],
                routes=[
                    _route("primary", [[280, 455], [520, 455], [760, 415], [905, 190]], "#FF7D62", blocked=True),
                    _route("reroute", [[280, 455], [130, 455], [85, 520]], "#F5B74D", label="EMS"),
                ],
                labels=[_label("Safe Lane", 905, 135), _label("Reroute Triggered", 670, 395, color="#F5B74D")],
            ),
            _step(
                timecodes[2],
                hazards=["Fire spread", "Dense smoke", "Barrier deployed"],
                blocked="Right lane + staging lane",
                rerouted=4,
                visibility=46,
                risk=76,
                agents=[
                    _agent("a1", 200, 495, role="responder", color="#FFD38E"),
                    _agent("a2", 120, 520, role="responder", color="#FFD38E"),
                    _agent("a3", 560, 430, role="bystander"),
                    _agent("a4", 680, 420, role="victim", color="#FFD38E"),
                    _agent("a5", 730, 400, role="victim", color="#FFD38E"),
                    _agent("a6", 560, 520, role="responder", color="#FFD38E"),
                ],
                fires=[_fire("f1", 592, 372, 1.42), _fire("f2", 760, 370, 0.82, 0.8)],
                smokes=[_smoke("s1", 470, 235, 2.45, 0.56), _smoke("s2", 720, 240, 1.2, 0.22)],
                obstacles=[
                    _obstacle("car1", "vehicle", 430, 250, 200, 110, opacity=1.0),
                    _obstacle("car2", "vehicle", 700, 262, 185, 105, opacity=1.0),
                    _obstacle("barrier", "barrier", 685, 420, 190, 42, opacity=1.0),
                ],
                routes=[
                    _route("primary", [[420, 455], [760, 415], [905, 190]], "#FF7D62", blocked=True),
                    _route("reroute", [[200, 495], [120, 495], [85, 520]], "#F5B74D", label="EMS"),
                ],
                labels=[_label("EMS", 30, 480), _label("Smoke Density", 418, 105)],
            ),
            _step(
                timecodes[3],
                hazards=["Fire spread", "Dense smoke", "Bystander intrusion"],
                blocked="Right lane + approach",
                rerouted=5,
                visibility=34,
                risk=87,
                agents=[
                    _agent("a1", 110, 520, role="responder", color="#FFD38E"),
                    _agent("a2", 90, 500, role="responder", color="#FFD38E"),
                    _agent("a3", 690, 460, role="bystander", color="#F9A17A"),
                    _agent("a4", 790, 435, role="victim", color="#F9A17A"),
                    _agent("a5", 845, 412, role="victim", color="#F9A17A"),
                    _agent("a6", 620, 520, role="responder", color="#FFD38E"),
                ],
                fires=[_fire("f1", 602, 370, 1.6), _fire("f2", 770, 364, 1.0, 0.9)],
                smokes=[_smoke("s1", 440, 220, 2.85, 0.68), _smoke("s2", 700, 232, 1.5, 0.34)],
                obstacles=[
                    _obstacle("car1", "vehicle", 430, 250, 200, 110, opacity=1.0),
                    _obstacle("car2", "vehicle", 700, 262, 185, 105, opacity=1.0),
                    _obstacle("barrier", "barrier", 680, 418, 200, 44, opacity=1.0),
                ],
                routes=[
                    _route("primary", [[520, 455], [760, 415], [905, 190]], "#FF7D62", blocked=True),
                    _route("reroute", [[150, 500], [100, 500], [80, 520]], "#F5B74D", label="EMS"),
                ],
                labels=[_label("EMS", 30, 480), _label("Fire Zone", 610, 326)],
            ),
            _step(
                timecodes[4],
                hazards=["Multiple hazards", "Very low visibility", "Responder re-plan"],
                blocked="Right lane + staging",
                rerouted=5,
                visibility=28,
                risk=93,
                agents=[
                    _agent("a1", 88, 520, role="responder", color="#7AF0C7"),
                    _agent("a2", 78, 500, role="responder", color="#7AF0C7"),
                    _agent("a3", 720, 470, role="bystander", color="#F58C7B"),
                    _agent("a4", 820, 440, role="victim", color="#F58C7B"),
                    _agent("a5", 875, 420, role="victim", color="#F58C7B"),
                    _agent("a6", 640, 520, role="responder", color="#FFD38E"),
                ],
                fires=[_fire("f1", 612, 368, 1.76), _fire("f2", 780, 360, 1.12, 0.95)],
                smokes=[_smoke("s1", 420, 210, 3.1, 0.76), _smoke("s2", 675, 225, 1.8, 0.42)],
                obstacles=[
                    _obstacle("car1", "vehicle", 430, 250, 200, 110, opacity=1.0),
                    _obstacle("car2", "vehicle", 700, 262, 185, 105, opacity=1.0),
                    _obstacle("barrier", "barrier", 680, 418, 205, 44, opacity=1.0),
                ],
                routes=[
                    _route("primary", [[540, 455], [760, 415], [905, 190]], "#FF7D62", blocked=True, opacity=0.7),
                    _route("reroute", [[150, 500], [100, 500], [80, 520]], "#F5B74D", label="EMS"),
                ],
                labels=[_label("EMS", 30, 480), _label("Smoke Density", 388, 100)],
            ),
        ]

    return {
        "scenario": spec.scenario_key,
        "title": spec.title,
        "mode": "Stress-Tested" if stress else "Baseline",
        "map": {"width": 1000, "height": 620, "layout": "intersection", "blocks": blocks, "exits": exits},
        "steps": steps,
    }


def _public_payload(spec: ScenarioSpec, timecodes: list[str], stress: bool) -> dict:
    fixtures = [
        {"x": 105, "y": 135, "w": 130, "h": 110, "kind": "kiosk"},
        {"x": 105, "y": 355, "w": 130, "h": 110, "kind": "kiosk"},
        {"x": 760, "y": 145, "w": 155, "h": 85, "kind": "aed"},
        {"x": 760, "y": 355, "w": 155, "h": 110, "kind": "bench"},
    ]
    exits = [
        {"id": "A", "label": "Exit A", "x": 915, "y": 278, "w": 48, "h": 84},
        {"id": "B", "label": "Exit B", "x": 28, "y": 278, "w": 48, "h": 84},
    ]

    if not stress:
        steps = [
            _step(
                timecodes[0],
                hazards=["Medical collapse", "Crowd occlusion"],
                blocked="None",
                rerouted=0,
                visibility=90,
                risk=30,
                agents=[
                    _agent("a1", 210, 320, role="bystander"),
                    _agent("a2", 290, 280, role="bystander"),
                    _agent("a3", 390, 310, role="security"),
                    _agent("a4", 520, 320, role="victim", color="#FFD38E"),
                    _agent("a5", 640, 350, role="bystander"),
                ],
                fires=[],
                smokes=[_smoke("s1", 520, 310, 0.7, 0.08)],
                obstacles=[
                    _obstacle("spill", "spill", 510, 360, 80, 36, opacity=0.55),
                    _obstacle("crowd", "barrier", 420, 250, 90, 34, opacity=0.0),
                ],
                routes=[_route("primary", [[390, 310], [680, 310], [920, 320]], "#58D1B8", label="Exit A")],
                labels=[_label("Exit A", 905, 266), _label("Exit B", 18, 266), _label("AED", 814, 138)],
            ),
            _step(
                timecodes[1],
                hazards=["Crowd compression", "AED delay"],
                blocked="None",
                rerouted=0,
                visibility=82,
                risk=42,
                agents=[
                    _agent("a1", 260, 320, role="bystander"),
                    _agent("a2", 340, 280, role="bystander"),
                    _agent("a3", 450, 310, role="security"),
                    _agent("a4", 520, 320, role="victim", color="#FFD38E"),
                    _agent("a5", 700, 338, role="bystander"),
                ],
                fires=[],
                smokes=[_smoke("s1", 520, 310, 0.95, 0.12)],
                obstacles=[
                    _obstacle("spill", "spill", 510, 360, 90, 38, opacity=0.68),
                    _obstacle("crowd", "barrier", 420, 250, 90, 34, opacity=0.25),
                ],
                routes=[_route("primary", [[450, 310], [700, 310], [920, 320]], "#58D1B8", label="Exit A")],
                labels=[_label("Exit A", 905, 266), _label("Exit B", 18, 266), _label("AED", 814, 138)],
            ),
            _step(
                timecodes[2],
                hazards=["Crowd compression", "Blocked AED route"],
                blocked="AED route",
                rerouted=2,
                visibility=72,
                risk=55,
                agents=[
                    _agent("a1", 320, 330, role="bystander"),
                    _agent("a2", 400, 300, role="bystander"),
                    _agent("a3", 520, 312, role="security"),
                    _agent("a4", 520, 320, role="victim", color="#FFD38E"),
                    _agent("a5", 760, 330, role="bystander"),
                ],
                fires=[],
                smokes=[_smoke("s1", 520, 310, 1.2, 0.18)],
                obstacles=[
                    _obstacle("spill", "spill", 510, 360, 100, 40, opacity=0.76),
                    _obstacle("crowd", "barrier", 420, 250, 120, 36, opacity=1.0),
                ],
                routes=[
                    _route("primary", [[520, 312], [760, 312], [920, 320]], "#FF7D62", blocked=True),
                    _route("reroute", [[520, 312], [240, 312], [50, 320]], "#F5B74D", label="Exit B"),
                ],
                labels=[_label("Exit A", 905, 266), _label("Exit B", 18, 266), _label("Reroute Triggered", 345, 230, color="#F5B74D")],
            ),
            _step(
                timecodes[3],
                hazards=["Crowd compression", "Blocked route", "Communication noise"],
                blocked="AED route",
                rerouted=3,
                visibility=65,
                risk=63,
                agents=[
                    _agent("a1", 250, 330, role="bystander", color="#FFD38E"),
                    _agent("a2", 170, 320, role="bystander", color="#FFD38E"),
                    _agent("a3", 430, 340, role="security"),
                    _agent("a4", 520, 320, role="victim", color="#FFD38E"),
                    _agent("a5", 820, 350, role="bystander"),
                ],
                fires=[],
                smokes=[_smoke("s1", 520, 310, 1.38, 0.22)],
                obstacles=[
                    _obstacle("spill", "spill", 510, 360, 100, 40, opacity=0.82),
                    _obstacle("crowd", "barrier", 420, 250, 120, 36, opacity=1.0),
                ],
                routes=[
                    _route("primary", [[430, 340], [760, 340], [920, 320]], "#FF7D62", blocked=True, opacity=0.68),
                    _route("reroute", [[430, 340], [180, 340], [50, 320]], "#F5B74D", label="Exit B"),
                ],
                labels=[_label("Exit A", 905, 266), _label("Exit B", 18, 266), _label("Exit B", 18, 266)],
            ),
            _step(
                timecodes[4],
                hazards=["Crowd compression", "Blocked route", "Delayed equipment"],
                blocked="AED route",
                rerouted=3,
                visibility=60,
                risk=68,
                agents=[
                    _agent("a1", 88, 320, role="bystander", color="#7AF0C7"),
                    _agent("a2", 52, 320, role="bystander", color="#7AF0C7"),
                    _agent("a3", 340, 360, role="security"),
                    _agent("a4", 520, 320, role="victim", color="#FFD38E"),
                    _agent("a5", 860, 355, role="bystander"),
                ],
                fires=[],
                smokes=[_smoke("s1", 520, 310, 1.55, 0.24)],
                obstacles=[
                    _obstacle("spill", "spill", 510, 360, 110, 42, opacity=0.86),
                    _obstacle("crowd", "barrier", 420, 250, 120, 36, opacity=1.0),
                ],
                routes=[
                    _route("primary", [[520, 320], [760, 320], [920, 320]], "#FF7D62", blocked=True, opacity=0.58),
                    _route("reroute", [[300, 340], [120, 340], [50, 320]], "#F5B74D", label="Exit B"),
                ],
                labels=[_label("Exit A", 905, 266), _label("Exit B", 18, 266)],
            ),
        ]
    else:
        steps = [
            _step(
                timecodes[0],
                hazards=["Medical collapse", "Crowd occlusion", "High noise"],
                blocked="None",
                rerouted=0,
                visibility=82,
                risk=44,
                agents=[
                    _agent("a1", 210, 320, role="bystander"),
                    _agent("a2", 280, 280, role="bystander"),
                    _agent("a3", 360, 310, role="security"),
                    _agent("a4", 520, 320, role="victim", color="#FFD38E"),
                    _agent("a5", 620, 340, role="bystander"),
                    _agent("a6", 710, 310, role="bystander"),
                    _agent("a7", 450, 250, role="bystander"),
                ],
                fires=[],
                smokes=[_smoke("s1", 520, 310, 0.9, 0.14)],
                obstacles=[
                    _obstacle("spill", "spill", 510, 360, 90, 38, opacity=0.7),
                    _obstacle("crowd", "barrier", 420, 250, 110, 34, opacity=0.3),
                ],
                routes=[_route("primary", [[360, 310], [700, 310], [920, 320]], "#58D1B8", label="Exit A")],
                labels=[_label("Exit A", 905, 266), _label("Exit B", 18, 266), _label("AED", 814, 138)],
            ),
            _step(
                timecodes[1],
                hazards=["Crowd compression", "AED delay", "Wrong witness signal"],
                blocked="Partial AED route",
                rerouted=2,
                visibility=70,
                risk=58,
                agents=[
                    _agent("a1", 260, 330, role="bystander"),
                    _agent("a2", 340, 290, role="bystander"),
                    _agent("a3", 440, 318, role="security"),
                    _agent("a4", 520, 320, role="victim", color="#FFD38E"),
                    _agent("a5", 700, 350, role="bystander"),
                    _agent("a6", 780, 330, role="bystander"),
                    _agent("a7", 520, 260, role="bystander"),
                ],
                fires=[],
                smokes=[_smoke("s1", 520, 310, 1.1, 0.2)],
                obstacles=[
                    _obstacle("spill", "spill", 510, 360, 100, 40, opacity=0.82),
                    _obstacle("crowd", "barrier", 410, 245, 130, 38, opacity=0.9),
                ],
                routes=[
                    _route("primary", [[440, 318], [760, 318], [920, 320]], "#FF7D62", blocked=True, opacity=0.8),
                    _route("reroute", [[440, 318], [200, 318], [50, 320]], "#F5B74D", label="Exit B"),
                ],
                labels=[_label("Exit A", 905, 266), _label("Exit B", 18, 266), _label("Reroute Triggered", 332, 236, color="#F5B74D")],
            ),
            _step(
                timecodes[2],
                hazards=["Crowd compression", "Blocked AED route", "Language barrier"],
                blocked="AED route + center corridor",
                rerouted=4,
                visibility=58,
                risk=72,
                agents=[
                    _agent("a1", 300, 340, role="bystander", color="#FFD38E"),
                    _agent("a2", 220, 330, role="bystander", color="#FFD38E"),
                    _agent("a3", 520, 340, role="security"),
                    _agent("a4", 520, 320, role="victim", color="#FFD38E"),
                    _agent("a5", 760, 360, role="bystander"),
                    _agent("a6", 850, 340, role="bystander"),
                    _agent("a7", 600, 260, role="bystander"),
                ],
                fires=[],
                smokes=[_smoke("s1", 520, 310, 1.35, 0.28), _smoke("s2", 760, 250, 0.8, 0.12)],
                obstacles=[
                    _obstacle("spill", "spill", 510, 360, 105, 42, opacity=0.88),
                    _obstacle("crowd", "barrier", 410, 245, 145, 40, opacity=1.0),
                ],
                routes=[
                    _route("primary", [[520, 340], [760, 340], [920, 320]], "#FF7D62", blocked=True),
                    _route("reroute", [[520, 340], [220, 340], [50, 320]], "#F5B74D", label="Exit B"),
                ],
                labels=[_label("Exit A", 905, 266), _label("Exit B", 18, 266), _label("Smoke Density", 676, 170)],
            ),
            _step(
                timecodes[3],
                hazards=["Crowd compression", "Blocked route", "Delayed equipment", "Noise"],
                blocked="Center corridor",
                rerouted=5,
                visibility=44,
                risk=84,
                agents=[
                    _agent("a1", 200, 340, role="bystander", color="#FFD38E"),
                    _agent("a2", 120, 330, role="bystander", color="#FFD38E"),
                    _agent("a3", 430, 360, role="security"),
                    _agent("a4", 520, 320, role="victim", color="#FFD38E"),
                    _agent("a5", 820, 370, role="bystander", color="#F9A17A"),
                    _agent("a6", 900, 350, role="bystander", color="#F9A17A"),
                    _agent("a7", 650, 280, role="bystander"),
                ],
                fires=[],
                smokes=[_smoke("s1", 520, 310, 1.55, 0.34), _smoke("s2", 780, 250, 1.05, 0.18)],
                obstacles=[
                    _obstacle("spill", "spill", 510, 360, 110, 44, opacity=0.92),
                    _obstacle("crowd", "barrier", 405, 242, 150, 42, opacity=1.0),
                ],
                routes=[
                    _route("primary", [[520, 360], [780, 360], [920, 320]], "#FF7D62", blocked=True),
                    _route("reroute", [[430, 360], [160, 360], [50, 320]], "#F5B74D", label="Exit B"),
                ],
                labels=[_label("Exit A", 905, 266), _label("Exit B", 18, 266), _label("Reroute Triggered", 290, 236, color="#F5B74D")],
            ),
            _step(
                timecodes[4],
                hazards=["Multiple crowd hazards", "Low visibility", "Route instability"],
                blocked="Center corridor + AED route",
                rerouted=6,
                visibility=34,
                risk=90,
                agents=[
                    _agent("a1", 88, 320, role="bystander", color="#7AF0C7"),
                    _agent("a2", 58, 320, role="bystander", color="#7AF0C7"),
                    _agent("a3", 330, 375, role="security"),
                    _agent("a4", 520, 320, role="victim", color="#FFD38E"),
                    _agent("a5", 860, 380, role="bystander", color="#F58C7B"),
                    _agent("a6", 930, 360, role="bystander", color="#F58C7B"),
                    _agent("a7", 700, 300, role="bystander"),
                ],
                fires=[],
                smokes=[_smoke("s1", 520, 310, 1.75, 0.42), _smoke("s2", 790, 250, 1.2, 0.22)],
                obstacles=[
                    _obstacle("spill", "spill", 510, 360, 115, 46, opacity=0.96),
                    _obstacle("crowd", "barrier", 405, 242, 155, 42, opacity=1.0),
                ],
                routes=[
                    _route("primary", [[520, 360], [780, 360], [920, 320]], "#FF7D62", blocked=True, opacity=0.62),
                    _route("reroute", [[330, 375], [140, 375], [50, 320]], "#F5B74D", label="Exit B"),
                ],
                labels=[_label("Exit A", 905, 266), _label("Exit B", 18, 266)],
            ),
        ]

    return {
        "scenario": spec.scenario_key,
        "title": spec.title,
        "mode": "Stress-Tested" if stress else "Baseline",
        "map": {"width": 1000, "height": 620, "layout": "concourse", "fixtures": fixtures, "exits": exits},
        "steps": steps,
    }
