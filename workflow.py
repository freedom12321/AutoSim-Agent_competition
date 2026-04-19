from __future__ import annotations

import json
from dataclasses import asdict
from datetime import datetime
from pathlib import Path
from typing import Callable, Optional

from autosim_agent.agents.critic import CriticAgent
from autosim_agent.agents.improver import ImprovementAgent
from autosim_agent.agents.planner import ScenarioPlannerAgent
from autosim_agent.agents.storyboard import StoryboardGeneratorAgent
from autosim_agent.services.image_provider import ImageProvider
from autosim_agent.services.llm_provider import LLMProvider
from autosim_agent.services.video_provider import VideoProvider
from autosim_agent.utils.render import build_video_prompt, ensure_output_dirs
from autosim_agent.utils.schemas import PipelineRun, ScenarioInput, ScenarioVersion, VideoArtifact


StatusCallback = Optional[Callable[[str, float, str], None]]


class AutoSimWorkflow:
    def __init__(self, base_dir: Path | None = None) -> None:
        self.base_dir = Path(base_dir or Path(__file__).resolve().parent)
        self.outputs_dir = ensure_output_dirs(self.base_dir)
        self.llm_provider = LLMProvider()
        self.image_provider = ImageProvider(self.outputs_dir)
        self.video_provider = VideoProvider(self.outputs_dir)
        self.planner = ScenarioPlannerAgent(self.llm_provider)
        self.storyboard = StoryboardGeneratorAgent()
        self.critic = CriticAgent(self.llm_provider)
        self.improver = ImprovementAgent(self.llm_provider)

    def run(self, scenario_input: ScenarioInput, status_callback: StatusCallback = None) -> PipelineRun:
        run_id = datetime.now().strftime("%Y%m%d-%H%M%S")
        run_dir = self.outputs_dir / run_id
        run_dir.mkdir(parents=True, exist_ok=True)

        self._notify(status_callback, "Planning", 0.08, "Planner agent is building the baseline simulation brief.")
        spec_v1 = self.planner.run(scenario_input)

        self._notify(status_callback, "Storyboarding", 0.22, "Storyboard agent is turning the plan into four keyframes.")
        frames_v1 = self.storyboard.run(spec_v1)
        frames_v1 = self.image_provider.render_storyboard(spec_v1, frames_v1, run_dir / "v1")

        video_mode_note = (
            "Video service is creating a live Seedance 2.0 task for Version 1."
            if self.video_provider.enable_live
            else "Video service is creating a local Seedance-compatible demo task for Version 1."
        )
        self._notify(status_callback, "Video Generation", 0.38, video_mode_note)
        prompt_v1 = build_video_prompt(spec_v1, frames_v1)
        task_v1 = self.video_provider.create_video_task(
            prompt_v1,
            storyboard_paths=[frame.render_path for frame in frames_v1 if frame.render_path],
            run_dir=run_dir,
            version_label="v1",
            first_frame_path=frames_v1[0].render_path,
        )
        task_v1 = self.video_provider.wait_for_result(
            task_v1["id"],
            status_callback=lambda state: self._notify(
                status_callback,
                "Video Generation",
                0.46 if state == "queued" else 0.52,
                f"Version 1 task status: {state}",
            ),
        )

        self._notify(status_callback, "Critique", 0.6, "Critic agent is scoring Version 1 for realism and training value.")
        critique_v1 = self.critic.run(spec_v1, label="Version 1")

        self._notify(status_callback, "Improvement", 0.7, "Improvement agent is raising difficulty and adding edge cases.")
        spec_v2, what_changed = self.improver.run(spec_v1, critique_v1)
        frames_v2 = self.storyboard.run(spec_v2)
        frames_v2 = self.image_provider.render_storyboard(spec_v2, frames_v2, run_dir / "v2")
        prompt_v2 = build_video_prompt(spec_v2, frames_v2)

        task_v2 = self.video_provider.create_video_task(
            prompt_v2,
            storyboard_paths=[frame.render_path for frame in frames_v2 if frame.render_path],
            run_dir=run_dir,
            version_label="v2",
            first_frame_path=frames_v2[0].render_path,
        )
        task_v2 = self.video_provider.wait_for_result(
            task_v2["id"],
            status_callback=lambda state: self._notify(
                status_callback,
                "Improvement",
                0.8 if state == "queued" else 0.88,
                f"Version 2 task status: {state}",
            ),
        )

        critique_v2 = self.critic.run(spec_v2, label="Version 2")
        self._notify(status_callback, "Final Comparison", 1.0, "Version 1 and Version 2 are ready for side-by-side review.")

        version1 = ScenarioVersion(
            label="Version 1",
            spec=spec_v1,
            frames=frames_v1,
            video=self._build_video_artifact(task_v1, prompt_v1),
            critique=critique_v1,
        )
        version2 = ScenarioVersion(
            label="Version 2",
            spec=spec_v2,
            frames=frames_v2,
            video=self._build_video_artifact(task_v2, prompt_v2),
            critique=critique_v2,
            what_changed=what_changed,
        )

        pipeline = PipelineRun(
            run_id=run_id,
            user_input=scenario_input,
            version1=version1,
            version2=version2,
            architecture_blurb=(
                "AutoSim Agent pairs Seed 2.0 planning, Seedream 5.0 storyboard generation, Seedance 2.0 video tasks, "
                "a critic, and an improver to create simulation assets that get stronger after each critique."
            ),
            why_it_matters=(
                "Physical AI systems learn more effectively when the environment generator notices blind spots and introduces "
                "new edge cases like blocked exits, sensing noise, crowd pressure, and reduced visibility."
            ),
            future_vision=[
                "robotics training for warehouse and field-response agents",
                "autonomous vehicle edge-case rehearsal before real-world deployment",
                "adaptive safety drills that keep changing as the trainee improves",
                "embodied AI evaluation suites that auto-generate harder benchmark variants",
            ],
            created_at=datetime.now().isoformat(timespec="seconds"),
        )
        self._persist_run(run_dir, pipeline)
        return pipeline

    def _build_video_artifact(self, task: dict, prompt: str) -> VideoArtifact:
        local_paths = task.get("local_paths", {})
        content = task.get("content", {})
        provider_mode = task.get("metadata", {}).get("provider_mode", "live" if self.video_provider.enable_live else "mock")
        return VideoArtifact(
            task_id=task["id"],
            status=task.get("status", "succeeded"),
            prompt=prompt,
            result_url=content.get("video_url", ""),
            poster_url=Path(local_paths.get("poster", "")).as_uri() if local_paths.get("poster") else "",
            last_frame_url=content.get("last_frame_url", ""),
            local_video_path=local_paths.get("video", ""),
            local_poster_path=local_paths.get("poster", ""),
            local_last_frame_path=local_paths.get("last_frame", ""),
            provider_mode=provider_mode,
            created_at=task.get("created_at", 0),
            updated_at=task.get("updated_at", 0),
            metadata={
                **task.get("metadata", {}),
                "model": task.get("model", self.video_provider.model),
                "usage": task.get("usage", {}),
                "revised_prompt": task.get("revised_prompt", prompt),
            },
        )

    def _persist_run(self, run_dir: Path, pipeline: PipelineRun) -> None:
        (run_dir / "pipeline_run.json").write_text(json.dumps(asdict(pipeline), indent=2), encoding="utf-8")

    def _notify(self, callback: StatusCallback, step: str, progress: float, note: str) -> None:
        if callback:
            callback(step, progress, note)
