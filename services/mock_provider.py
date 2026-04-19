from __future__ import annotations

import hashlib
import random
from copy import deepcopy
from typing import Dict, List, Tuple

from autosim_agent.utils.schemas import CritiqueReport, RubricScores, ScenarioInput, ScenarioSpec, StoryboardFrame, TimelineBeat
from autosim_agent.utils.scoring import score_scenario


SCENARIO_LIBRARY: Dict[str, Dict[str, object]] = {
    "Car accident at night": {
        "scenario_key": "car_accident_night",
        "title": "Nighttime Multi-Vehicle Collision",
        "environment": "A wet urban intersection at 11:20 PM with reflective asphalt, intermittent street lamps, and passing traffic that has not fully slowed down.",
        "actors": [
            "driver trapped in a compact sedan",
            "dazed passenger seated on the curb",
            "two bystanders trying to help",
            "incoming EMS team",
        ],
        "hazards": [
            "fuel dripping from the front axle",
            "partial lane obstruction from spun vehicle debris",
            "visibility loss from rain mist and glare",
        ],
        "timeline": [
            "The sedan rests sideways across the intersection while hazard lights pulse across the wet road.",
            "A bystander walks into traffic to wave cars around the scene.",
            "The passenger tries to stand and nearly falls back onto broken glass.",
            "Responders must secure the perimeter before beginning triage.",
        ],
        "realism_notes": [
            "headlights scatter across rain mist",
            "reflective emergency strobes on wet asphalt",
            "conflicting witness directions",
        ],
        "hook": "The trainee must balance scene safety with immediate victim assessment under poor visibility.",
        "success_criteria": [
            "isolate the live traffic lane",
            "triage both visible casualties",
            "identify the fuel leak before extraction",
        ],
    },
    "Warehouse fire evacuation": {
        "scenario_key": "warehouse_fire",
        "title": "Warehouse Fire Evacuation",
        "environment": "A fulfillment warehouse loading zone with pallet racks, alarm strobes, rolling smoke under the ceiling, and narrow exit corridors.",
        "actors": [
            "warehouse supervisor",
            "forklift operator near loading bay",
            "worker coughing near a side aisle",
            "evacuation team lead",
        ],
        "hazards": [
            "smoke reducing visibility between pallet rows",
            "forklift parked across part of the evacuation path",
            "overheated electrical cabinet near the loading door",
        ],
        "timeline": [
            "The fire alarm activates and workers begin moving toward the nearest exit.",
            "A stalled forklift narrows the main route and slows the crowd.",
            "A worker calls out that someone is still near the mezzanine stairs.",
            "Responders must reroute the evacuation and search for the missing worker.",
        ],
        "realism_notes": [
            "alarm strobes cut through haze",
            "smoke banks under warehouse lighting",
            "forklift warning beeps continue in the background",
        ],
        "hook": "The trainee must keep flow moving while handling low visibility and a partially blocked egress path.",
        "success_criteria": [
            "redirect evacuees to a safe alternate exit",
            "locate the missing worker",
            "prevent responders from entering a worsening smoke pocket",
        ],
    },
    "Person collapsing in a public place": {
        "scenario_key": "public_collapse",
        "title": "Public Medical Collapse Response",
        "environment": "A crowded transit concourse during the evening commute with overhead announcements, glass reflections, and a constantly moving crowd.",
        "actors": [
            "collapsed adult near ticket kiosks",
            "panicked friend shouting for help",
            "security guard arriving from the far end of the platform",
            "bystanders forming a loose circle",
        ],
        "hazards": [
            "crowd occlusion around the casualty",
            "ambient noise obscuring verbal instructions",
            "slipping hazard from a spilled drink nearby",
        ],
        "timeline": [
            "The victim drops near the ticket kiosks and the crowd begins to cluster around them.",
            "A friend shouts incomplete medical history while pointing in two directions at once.",
            "Security arrives but the AED cabinet is not immediately visible from the response position.",
            "The trainee must control the crowd, request equipment, and establish a clean treatment zone.",
        ],
        "realism_notes": [
            "echoing public announcements compete with responder voice commands",
            "crowd members hold up phones and partially block access",
            "polished floor reflections make the scene feel busy and real",
        ],
        "hook": "The trainee must create order fast enough to deliver care in a noisy, space-constrained environment.",
        "success_criteria": [
            "clear a treatment perimeter",
            "assign a bystander to retrieve an AED",
            "maintain communication despite background noise",
        ],
    },
}


DIFFICULTY_ADJUSTMENTS = {
    "Easy": {
        "hazards": ["scene remains mostly single-threaded"],
        "realism_notes": ["victim locations stay obvious"],
        "timeline_suffix": "The incident remains contained enough for a clean primary response path.",
        "version_notes": ["Easy baseline emphasizes clarity over edge-case pressure."],
    },
    "Medium": {
        "hazards": ["one secondary complication emerges after the initial response"],
        "realism_notes": ["scene cues compete for responder attention"],
        "timeline_suffix": "One extra complication appears after the initial response begins.",
        "version_notes": ["Medium baseline adds uncertainty without overwhelming trainees."],
    },
    "Hard": {
        "hazards": [
            "secondary hazard forces route replanning",
            "one responder-relevant edge case appears late in the scenario",
        ],
        "realism_notes": ["multiple cues compete at the worst possible moment", "scene timing punishes tunnel vision"],
        "timeline_suffix": "A late-stage twist forces the trainee to reprioritize in real time.",
        "version_notes": ["Hard baseline intentionally stresses situational awareness and prioritization."],
    },
}


IMPROVEMENTS = {
    "car_accident_night": [
        "Added a second impacted vehicle that blocks ambulance staging.",
        "Introduced heavier glare and intermittent emergency strobes to reduce visibility.",
        "Added a confused bystander who steps back into the live lane mid-response.",
    ],
    "warehouse_fire": [
        "Added denser smoke that lowers visibility near the alternate exit.",
        "Introduced a second victim near the mezzanine stairs.",
        "Added falling debris and a blocked primary exit to force rerouting.",
    ],
    "public_collapse": [
        "Added crowd compression that partially occludes the casualty.",
        "Introduced delayed AED access and a witness language barrier.",
        "Added a false lead from a panicked friend to test prioritization.",
    ],
}


SCENE_TITLES = {
    "car_accident_night": [
        "Initial Crash",
        "Traffic Spillover",
        "Secondary Impact",
        "Triage Under Glare",
        "Scene Stabilization",
    ],
    "warehouse_fire": [
        "Alarm Trigger",
        "Smoke Growth",
        "Blocked Exit",
        "Split Response",
        "Adaptive Re-Plan",
    ],
    "public_collapse": [
        "Medical Collapse",
        "Crowd Compression",
        "Equipment Delay",
        "Perimeter Control",
        "Critical Re-Prioritization",
    ],
}


def _seeded_rng(value: str) -> random.Random:
    digest = hashlib.sha1(value.encode("utf-8")).hexdigest()
    return random.Random(int(digest[:8], 16))


class MockSeedStudio:
    def plan_scenario(self, user_input: ScenarioInput) -> ScenarioSpec:
        base = deepcopy(SCENARIO_LIBRARY[user_input.scenario_name])
        diff = DIFFICULTY_ADJUSTMENTS[user_input.difficulty]
        goal = user_input.training_goal.strip() or "rapid hazard recognition and safe intervention"

        timeline = [
            TimelineBeat(timecode=f"00:{idx * 10:02d}", action=item)
            for idx, item in enumerate(base["timeline"])
        ]
        timeline.append(
            TimelineBeat(
                timecode=f"00:{len(timeline) * 10:02d}",
                action=str(diff["timeline_suffix"]),
            )
        )

        hazards = list(base["hazards"]) + list(diff["hazards"])
        realism_notes = list(base["realism_notes"]) + list(diff["realism_notes"])
        success_criteria = list(base["success_criteria"]) + [f"optimize decisions for {goal.lower()}"]

        return ScenarioSpec(
            scenario_key=str(base["scenario_key"]),
            title=str(base["title"]),
            difficulty=user_input.difficulty,
            training_focus=goal,
            environment=str(base["environment"]),
            actors=list(base["actors"]),
            hazards=hazards,
            timeline=timeline,
            objective=f"Train responders to handle {user_input.scenario_name.lower()} while optimizing for {goal.lower()}.",
            realism_notes=realism_notes,
            success_criteria=success_criteria,
            narrative_hook=str(base["hook"]),
            version_notes=list(diff["version_notes"]),
        )

    def make_storyboard(self, spec: ScenarioSpec) -> List[StoryboardFrame]:
        camera_plan = [
            "wide overhead establishing angle",
            "waist-high responder viewpoint",
            "tight handheld hazard check",
            "follow-through extraction angle",
            "high-angle tactical overview",
        ]
        motion_plan = [
            "slow dolly-in",
            "cautious lateral track",
            "handheld pivot toward the key hazard",
            "steady pull-back revealing the response zone",
            "subtle crane-up showing the full hazard field",
        ]
        lighting_plan = [
            "mixed practical lighting with realistic spill",
            "directional emergency lighting with strong contrast",
            "low-visibility diffusion with emergency highlights",
            "cool ambient fill with focused response lighting",
            "mixed emergency strobes and environmental spill for high realism",
        ]
        title_plan = SCENE_TITLES.get(
            spec.scenario_key,
            [
                "Initial Event",
                "Escalation",
                "Secondary Hazard",
                "Response Pivot",
                "Stabilization Window",
            ],
        )

        frames: List[StoryboardFrame] = []
        for idx, beat in enumerate(spec.timeline[:5], start=1):
            title = title_plan[idx - 1]
            description = beat.action
            prompt = (
                f"Emergency-response training keyframe for {spec.title}. "
                f"Moment {idx} at {beat.timecode}. Scene: {description}. Environment: {spec.environment}. "
                f"Actors: {', '.join(spec.actors[:3])}. Hazards: {', '.join(spec.hazards[:3])}. "
                f"Camera: {camera_plan[idx - 1]}. Lighting: {lighting_plan[idx - 1]}. "
                f"Documentary realism, physically plausible motion cues, grounded safety-training aesthetic."
            )
            frames.append(
                StoryboardFrame(
                    index=idx,
                    title=title,
                    scene_description=description,
                    image_prompt=prompt,
                    camera=camera_plan[idx - 1],
                    motion=motion_plan[idx - 1],
                    lighting=lighting_plan[idx - 1],
                    timecode=beat.timecode,
                    event_label=title,
                )
            )
        return frames

    def critique(self, spec: ScenarioSpec, label: str = "Version 1") -> CritiqueReport:
        scores = score_scenario(spec)
        bullets = []
        suggestions = []
        if scores.hazard_diversity < 8:
            bullets.append("The primary incident is credible, but secondary hazards are still too predictable.")
            suggestions.append("Introduce a new obstruction or competing hazard that forces route replanning.")
        if scores.edge_case_usefulness < 8:
            bullets.append("Edge-case pressure is limited, so the trainee can stay too linear in the response.")
            suggestions.append("Add a visibility problem, second casualty, or conflicting witness signal.")
        if scores.training_value < 8:
            bullets.append("Training objectives are clear, but the scenario can stress prioritization more effectively.")
            suggestions.append("Add one late-stage twist that changes the best next action.")
        if not bullets:
            bullets.append("The revised scenario now balances clarity, realism, and multi-variable decision pressure.")
            suggestions.append("Preserve the current version as a strong benchmark scenario.")

        summary = (
            f"{label} is a strong emergency-response baseline, but it can push autonomy and robotics training harder."
            if label == "Version 1"
            else f"{label} closes the main training gaps by adding more realistic sensing noise, blocked paths, and multi-actor pressure."
        )
        verdict = (
            "Good first pass for a demo, but the critic recommends tougher edge cases before using it as a benchmark."
            if label == "Version 1"
            else "Improved scenario is materially stronger for embodied AI training because the agent now has to re-plan under pressure."
        )
        return CritiqueReport(
            scores=scores,
            summary=summary,
            bullets=bullets,
            suggestions=suggestions[:3],
            verdict=verdict,
        )

    def improve(self, spec: ScenarioSpec, critique: CritiqueReport) -> Tuple[ScenarioSpec, List[str]]:
        improved = deepcopy(spec)
        changes = IMPROVEMENTS[spec.scenario_key]
        rng = _seeded_rng(spec.title + spec.training_focus)

        selected_changes = changes[:]
        rng.shuffle(selected_changes)
        selected_changes = selected_changes[:3]

        for change in selected_changes:
            improved.version_notes.append(change)

        if spec.scenario_key == "car_accident_night":
            improved.actors.append("second driver calling for help from a pickup truck")
            improved.hazards.extend(
                [
                    "second vehicle partially blocks EMS approach",
                    "bystander re-enters the live traffic lane",
                    "glare from emergency lights masks the fuel sheen",
                ]
            )
            improved.realism_notes.extend(
                [
                    "red-blue strobes distort depth perception",
                    "oncoming vehicles hesitate instead of stopping cleanly",
                ]
            )
            improved.timeline[0].action = "The initial crash throws debris into the live lane while hazard lights pulse across the rain-soaked intersection."
            improved.timeline[1].action = "Fuel sheen spreads across the asphalt as glare and mist make the spill harder to identify."
            improved.timeline[2].action = "A second vehicle clips the edge of the scene, shrinking the safe approach corridor."
            improved.timeline[3].action = "Responders arrive, but a confused bystander steps back into traffic and blocks the safest triage angle."
            improved.timeline[4].action = "Ambulance staging must be re-routed as flashing emergency lights and blocked access force a full scene re-plan."
        elif spec.scenario_key == "warehouse_fire":
            improved.actors.append("second worker disoriented near mezzanine stairs")
            improved.hazards.extend(
                [
                    "primary exit becomes blocked by falling debris",
                    "dense smoke pocket hides the alternate route marker",
                    "second victim appears near the mezzanine stairs",
                ]
            )
            improved.realism_notes.extend(
                [
                    "alarm strobes pulse through heavy smoke",
                    "debris falls near the route change point",
                ]
            )
            improved.timeline[0].action = "The alarm triggers as smoke begins to roll lower across the loading zone and workers turn toward the nearest exit."
            improved.timeline[1].action = "A stalled forklift narrows the route while denser smoke begins obscuring aisle markings."
            improved.timeline[2].action = "A second victim is found near the mezzanine stairs just as the primary exit becomes unusable."
            improved.timeline[3].action = "Falling debris and low visibility force the response team to split between rerouting evacuees and locating the missing worker."
            improved.timeline[4].action = "The commander reprioritizes the search as smoke thickens around the alternate exit and the hazard field keeps changing."
        else:
            improved.actors.append("commuter translating incomplete witness information")
            improved.hazards.extend(
                [
                    "crowd closes in and narrows responder access",
                    "AED cabinet is obscured behind a kiosk",
                    "a panicked friend gives a misleading medical cue",
                ]
            )
            improved.realism_notes.extend(
                [
                    "public announcements drown out first instructions",
                    "the crowd shifts unpredictably around the treatment area",
                ]
            )
            improved.timeline[0].action = "The victim collapses near the kiosks and the crowd immediately bunches around the casualty."
            improved.timeline[1].action = "Ambient noise and crowd compression make it hard for responders to clear a treatment corridor."
            improved.timeline[2].action = "The AED route is partially blocked, and the loudest witness gives the wrong direction at first."
            improved.timeline[3].action = "A translator steps in, but responders still need to stabilize the perimeter while equipment is delayed."
            improved.timeline[4].action = "The team must re-prioritize communication, crowd control, and treatment as the scene continues to shift."
        improved.success_criteria = list(dict.fromkeys(improved.success_criteria + critique.suggestions))

        return improved, selected_changes
