from __future__ import annotations

from autosim_agent.services.llm_provider import LLMProvider
from autosim_agent.utils.schemas import CritiqueReport, ScenarioSpec


class CriticAgent:
    def __init__(self, provider: LLMProvider) -> None:
        self.provider = provider

    def run(self, spec: ScenarioSpec, label: str = "Version 1") -> CritiqueReport:
        return self.provider.critique_scenario(spec, label=label)

