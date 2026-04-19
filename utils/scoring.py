from __future__ import annotations

from typing import Iterable

from autosim_agent.utils.schemas import RubricScores, ScenarioSpec


EDGE_CASE_KEYWORDS = {
    "blocked",
    "second",
    "visibility",
    "smoke",
    "debris",
    "fuel",
    "crowd",
    "language",
    "forklift",
    "strobe",
    "false lead",
    "multi",
}


def _clamp(value: int, low: int = 1, high: int = 10) -> int:
    return max(low, min(high, value))


def _keyword_hits(values: Iterable[str]) -> int:
    corpus = " ".join(values).lower()
    return sum(1 for token in EDGE_CASE_KEYWORDS if token in corpus)


def score_scenario(spec: ScenarioSpec) -> RubricScores:
    hazard_count = len(spec.hazards)
    actor_count = len(spec.actors)
    timeline_count = len(spec.timeline)
    realism_count = len(spec.realism_notes)
    success_count = len(spec.success_criteria)
    difficulty_base = {"Easy": 3, "Medium": 5, "Hard": 6}.get(spec.difficulty, 5)
    edge_hits = _keyword_hits(spec.hazards + spec.realism_notes + spec.version_notes)

    realism = _clamp(4 + min(realism_count, 2) + (1 if actor_count >= 4 else 0) + (1 if "night" in spec.environment.lower() else 0))
    difficulty = _clamp(difficulty_base + min(hazard_count // 3, 2) + (1 if "blocked" in " ".join(spec.hazards).lower() else 0))
    training_value = _clamp(4 + min(timeline_count, 4) // 2 + min(success_count, 6) // 3 + (1 if actor_count >= 4 else 0))
    hazard_diversity = _clamp(3 + min(hazard_count, 7))
    edge_case_usefulness = _clamp(3 + min(edge_hits, 6))

    return RubricScores(
        realism=realism,
        difficulty=difficulty,
        training_value=training_value,
        hazard_diversity=hazard_diversity,
        edge_case_usefulness=edge_case_usefulness,
    )


def score_delta(before: RubricScores, after: RubricScores) -> dict[str, int]:
    return {
        "realism": after.realism - before.realism,
        "difficulty": after.difficulty - before.difficulty,
        "training_value": after.training_value - before.training_value,
        "hazard_diversity": after.hazard_diversity - before.hazard_diversity,
        "edge_case_usefulness": after.edge_case_usefulness - before.edge_case_usefulness,
        "total": after.total - before.total,
    }
