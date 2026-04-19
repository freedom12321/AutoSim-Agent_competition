from __future__ import annotations

import json
import os
import time
from pathlib import Path
from typing import Callable, Optional

import requests
from PIL import Image


class VideoProvider:
    def __init__(self, output_root: Path) -> None:
        self.output_root = Path(output_root)
        self.tasks_dir = self.output_root / "_tasks"
        self.tasks_dir.mkdir(parents=True, exist_ok=True)
        self.api_key = os.getenv("BYTEPLUS_API_KEY") or os.getenv("ARK_API_KEY")
        self.base_url = os.getenv("BYTEPLUS_BASE_URL", "https://ark.ap-southeast.bytepluses.com/api/v3")
        self.model = os.getenv("BYTEPLUS_VIDEO_MODEL", "dreamina-seedance-2-0-fast-260128")
        self.enable_live = os.getenv("AUTOSIM_ENABLE_LIVE", "0") == "1" and bool(self.api_key)
        self.task_path = os.getenv("BYTEPLUS_VIDEO_TASKS_PATH", "/contents/generations/tasks")

    def create_video_task(
        self,
        prompt: str,
        storyboard_paths: Optional[list[str]] = None,
        run_dir: Optional[Path] = None,
        version_label: str = "v1",
        first_frame_path: Optional[str] = None,
    ) -> dict:
        if self.enable_live:
            try:
                return self._create_real_task(prompt, first_frame_path=first_frame_path)
            except Exception as exc:
                return self._create_mock_task(
                    prompt=prompt,
                    storyboard_paths=storyboard_paths or [],
                    run_dir=Path(run_dir) if run_dir else self.output_root,
                    version_label=version_label,
                    fallback_reason=str(exc),
                    requested_live=True,
                )
        return self._create_mock_task(
            prompt=prompt,
            storyboard_paths=storyboard_paths or [],
            run_dir=Path(run_dir) if run_dir else self.output_root,
            version_label=version_label,
            requested_live=self.enable_live,
        )

    def check_task_status(self, task_id: str) -> dict:
        if self.enable_live:
            try:
                return self._get_real_task(task_id)
            except Exception:
                pass
        task = self._read_task(task_id)
        elapsed = time.time() - task["metadata"]["started_at"]
        if task["status"] == "queued" and elapsed >= 0.35:
            task["status"] = "running"
        if task["status"] == "running" and elapsed >= 1.1:
            task["status"] = "succeeded"
        task["updated_at"] = int(time.time())
        self._write_task(task)
        return task

    def get_video_result(self, task_id: str) -> dict:
        if self.enable_live:
            try:
                return self._get_real_task(task_id)
            except Exception:
                pass
        task = self._read_task(task_id)
        task["status"] = "succeeded" if task["status"] not in {"failed", "cancelled"} else task["status"]
        task["updated_at"] = int(time.time())
        self._write_task(task)
        return task

    def wait_for_result(
        self,
        task_id: str,
        status_callback: Optional[Callable[[str], None]] = None,
        timeout_seconds: float = 8.0,
        poll_interval: float = 0.45,
    ) -> dict:
        deadline = time.time() + timeout_seconds
        while time.time() < deadline:
            task = self.check_task_status(task_id)
            if status_callback:
                status_callback(task["status"])
            if task["status"] in {"succeeded", "failed", "cancelled"}:
                return task
            time.sleep(poll_interval)
        return self.get_video_result(task_id)

    def _create_real_task(self, prompt: str, first_frame_path: Optional[str] = None) -> dict:
        headers = {"Authorization": f"Bearer {self.api_key}", "Content-Type": "application/json"}
        content = [{"type": "text", "text": prompt}]
        if first_frame_path and str(first_frame_path).startswith("http"):
            content.append({"type": "image_url", "image_url": {"url": first_frame_path}, "role": "first_frame"})

        payload = {"model": self.model, "content": content}
        # TODO: verify the exact REST path against the official BytePlus API explorer for your region before production use.
        response = requests.post(f"{self.base_url}{self.task_path}", headers=headers, json=payload, timeout=60)
        response.raise_for_status()
        task = response.json()
        task.setdefault("metadata", {})
        task["metadata"].update(
            {
                "provider_mode": "live",
                "requested_live": True,
                "api_key_present": bool(self.api_key),
                "model": self.model,
                "task_path": self.task_path,
            }
        )
        return task

    def _get_real_task(self, task_id: str) -> dict:
        headers = {"Authorization": f"Bearer {self.api_key}"}
        # TODO: verify the exact retrieve-task path against the official BytePlus API explorer before production use.
        response = requests.get(f"{self.base_url}{self.task_path}/{task_id}", headers=headers, timeout=60)
        response.raise_for_status()
        task = response.json()
        task.setdefault("metadata", {})
        task["metadata"].update(
            {
                "provider_mode": "live",
                "requested_live": True,
                "api_key_present": bool(self.api_key),
                "model": self.model,
                "task_path": self.task_path,
            }
        )
        return task

    def _create_mock_task(
        self,
        prompt: str,
        storyboard_paths: list[str],
        run_dir: Path,
        version_label: str,
        fallback_reason: str = "",
        requested_live: bool = False,
    ) -> dict:
        timestamp = int(time.time())
        task_id = f"cgt-{timestamp}-{version_label}"
        video_dir = run_dir / version_label
        gif_path, poster_path, last_frame_path = self._render_mock_video(video_dir, storyboard_paths, version_label)
        task = {
            "id": task_id,
            "status": "queued",
            "model": self.model,
            "content": {
                "video_url": Path(gif_path).as_uri(),
                "last_frame_url": Path(last_frame_path).as_uri(),
            },
            "local_paths": {
                "video": str(gif_path),
                "poster": str(poster_path),
                "last_frame": str(last_frame_path),
            },
            "revised_prompt": prompt,
            "usage": {"completion_tokens": 932},
            "created_at": timestamp,
            "updated_at": timestamp,
            "metadata": {
                "provider_mode": "mock",
                "requested_live": requested_live,
                "api_key_present": bool(self.api_key),
                "model": self.model,
                "task_path": self.task_path,
                "fallback_reason": fallback_reason,
                "started_at": time.time(),
                "prompt": prompt,
            },
        }
        self._write_task(task)
        return task

    def _render_mock_video(self, video_dir: Path, storyboard_paths: list[str], version_label: str) -> tuple[str, str, str]:
        video_dir.mkdir(parents=True, exist_ok=True)
        frames = [Image.open(path).convert("RGB") for path in storyboard_paths]
        if not frames:
            blank = Image.new("RGB", (1280, 720), (20, 20, 20))
            frames = [blank]

        animation_frames = []
        for idx, frame in enumerate(frames):
            animation_frames.append(frame.copy())
            if idx < len(frames) - 1:
                nxt = frames[idx + 1]
                for blend_ratio in (0.33, 0.66):
                    animation_frames.append(Image.blend(frame, nxt, blend_ratio))

        gif_path = video_dir / f"{version_label}_simulation.gif"
        poster_path = video_dir / f"{version_label}_poster.png"
        last_frame_path = video_dir / f"{version_label}_last_frame.png"

        animation_frames[0].save(
            gif_path,
            save_all=True,
            append_images=animation_frames[1:],
            duration=420,
            loop=0,
            optimize=False,
        )
        frames[0].save(poster_path)
        frames[-1].save(last_frame_path)
        return str(gif_path), str(poster_path), str(last_frame_path)

    def _task_file(self, task_id: str) -> Path:
        return self.tasks_dir / f"{task_id}.json"

    def _write_task(self, task: dict) -> None:
        self._task_file(task["id"]).write_text(json.dumps(task, indent=2), encoding="utf-8")

    def _read_task(self, task_id: str) -> dict:
        return json.loads(self._task_file(task_id).read_text(encoding="utf-8"))
