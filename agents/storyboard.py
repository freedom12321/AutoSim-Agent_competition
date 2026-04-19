from __future__ import annotations

from typing import List

from autosim_agent.services.mock_provider import MockSeedStudio
from autosim_agent.utils.schemas import ScenarioSpec, StoryboardFrame


class StoryboardGeneratorAgent:
    def __init__(self) -> None:
        self.mock = MockSeedStudio()

    def run(self, spec: ScenarioSpec) -> List[StoryboardFrame]:
        return self.mock.make_storyboard(spec)

