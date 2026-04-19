from __future__ import annotations

from autosim_agent.services.llm_provider import LLMProvider
from autosim_agent.utils.schemas import ScenarioInput, ScenarioSpec


class ScenarioPlannerAgent:
    def __init__(self, provider: LLMProvider) -> None:
        self.provider = provider

    def run(self, user_input: ScenarioInput) -> ScenarioSpec:
        return self.provider.plan_scenario(user_input)

