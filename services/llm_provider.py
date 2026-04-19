from __future__ import annotations

import json
import os
from typing import Optional

from openai import OpenAI

from autosim_agent.services.mock_provider import MockSeedStudio
from autosim_agent.utils.schemas import CritiqueReport, ScenarioInput, ScenarioSpec


class LLMProvider:
    def __init__(self) -> None:
        self.mock = MockSeedStudio()
        self.api_key = os.getenv("BYTEPLUS_API_KEY") or os.getenv("ARK_API_KEY")
        self.base_url = os.getenv("BYTEPLUS_BASE_URL", "https://ark.ap-southeast.bytepluses.com/api/v3")
        self.model = os.getenv("BYTEPLUS_TEXT_MODEL", "seed-2-0-lite-260228")
        self.enable_live = os.getenv("AUTOSIM_ENABLE_LIVE", "0") == "1" and bool(self.api_key)
        self.client: Optional[OpenAI] = None
        if self.enable_live:
            self.client = OpenAI(base_url=self.base_url, api_key=self.api_key)

    def plan_scenario(self, user_input: ScenarioInput) -> ScenarioSpec:
        if not self.client:
            return self.mock.plan_scenario(user_input)

        try:
            response = self.client.responses.create(
                model=self.model,
                input=(
                    "Return JSON with keys title, environment, actors, hazards, timeline, objective, realism_notes, "
                    "success_criteria, narrative_hook. Build a short but realistic emergency-response simulation.\n"
                    f"Scenario: {user_input.scenario_name}\nDifficulty: {user_input.difficulty}\n"
                    f"Training goal: {user_input.training_goal}"
                ),
                extra_body={"thinking": {"type": "disabled"}},
            )
            # TODO: replace the fallback parsing below with a stricter BytePlus structured-output call.
            payload = json.loads(response.output_text)
            scenario = self.mock.plan_scenario(user_input)
            scenario.title = payload.get("title", scenario.title)
            scenario.environment = payload.get("environment", scenario.environment)
            scenario.actors = payload.get("actors", scenario.actors)
            scenario.hazards = payload.get("hazards", scenario.hazards)
            scenario.objective = payload.get("objective", scenario.objective)
            scenario.realism_notes = payload.get("realism_notes", scenario.realism_notes)
            scenario.success_criteria = payload.get("success_criteria", scenario.success_criteria)
            scenario.narrative_hook = payload.get("narrative_hook", scenario.narrative_hook)
            return scenario
        except Exception:
            return self.mock.plan_scenario(user_input)

    def critique_scenario(self, spec: ScenarioSpec, label: str = "Version 1") -> CritiqueReport:
        if not self.client:
            return self.mock.critique(spec, label=label)

        # TODO: replace mock critique with a live Seed 2.0 critique prompt once the response schema is finalized.
        return self.mock.critique(spec, label=label)

    def improve_scenario(self, spec: ScenarioSpec, critique: CritiqueReport):
        # TODO: replace mock improvement with a live Seed 2.0 refinement loop once structured output is stable.
        return self.mock.improve(spec, critique)

