from __future__ import annotations

from autosim_agent.services.llm_provider import LLMProvider
from autosim_agent.utils.schemas import CritiqueReport, ScenarioSpec


class ImprovementAgent:
    def __init__(self, provider: LLMProvider) -> None:
        self.provider = provider

    def run(self, spec: ScenarioSpec, critique: CritiqueReport):
        return self.provider.improve_scenario(spec, critique)

