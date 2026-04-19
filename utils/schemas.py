from __future__ import annotations

from dataclasses import asdict, dataclass, field
from typing import Any, Dict, List, Optional


@dataclass
class TimelineBeat:
    timecode: str
    action: str


@dataclass
class ScenarioInput:
    scenario_name: str
    difficulty: str
    training_goal: str

    def as_key(self) -> str:
        return f"{self.scenario_name}|{self.difficulty}|{self.training_goal.strip().lower()}"


@dataclass
class ScenarioSpec:
    scenario_key: str
    title: str
    difficulty: str
    training_focus: str
    environment: str
    actors: List[str]
    hazards: List[str]
    timeline: List[TimelineBeat]
    objective: str
    realism_notes: List[str]
    success_criteria: List[str]
    narrative_hook: str
    version_notes: List[str] = field(default_factory=list)


@dataclass
class StoryboardFrame:
    index: int
    title: str
    scene_description: str
    image_prompt: str
    camera: str
    motion: str
    lighting: str
    timecode: str = ""
    event_label: str = ""
    render_path: Optional[str] = None


@dataclass
class RubricScores:
    realism: int
    difficulty: int
    training_value: int
    hazard_diversity: int
    edge_case_usefulness: int

    @property
    def total(self) -> int:
        return (
            self.realism
            + self.difficulty
            + self.training_value
            + self.hazard_diversity
            + self.edge_case_usefulness
        )


@dataclass
class CritiqueReport:
    scores: RubricScores
    summary: str
    bullets: List[str]
    suggestions: List[str]
    verdict: str


@dataclass
class VideoArtifact:
    task_id: str
    status: str
    prompt: str
    result_url: str
    poster_url: str
    last_frame_url: str
    local_video_path: str
    local_poster_path: str
    local_last_frame_path: str
    provider_mode: str
    created_at: int
    updated_at: int
    metadata: Dict[str, Any] = field(default_factory=dict)


@dataclass
class ScenarioVersion:
    label: str
    spec: ScenarioSpec
    frames: List[StoryboardFrame]
    video: VideoArtifact
    critique: CritiqueReport
    what_changed: List[str] = field(default_factory=list)


@dataclass
class PipelineRun:
    run_id: str
    user_input: ScenarioInput
    version1: ScenarioVersion
    version2: ScenarioVersion
    architecture_blurb: str
    why_it_matters: str
    future_vision: List[str]
    created_at: str

    def to_dict(self) -> Dict[str, Any]:
        return asdict(self)
