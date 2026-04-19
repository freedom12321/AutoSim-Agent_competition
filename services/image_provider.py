from __future__ import annotations

import os
from pathlib import Path
from typing import List, Tuple

import requests
from openai import OpenAI
from PIL import Image, ImageDraw, ImageFilter, ImageFont

from autosim_agent.utils.schemas import ScenarioSpec, StoryboardFrame


def _load_font(size: int, bold: bool = False) -> ImageFont.FreeTypeFont | ImageFont.ImageFont:
    candidates = [
        "/System/Library/Fonts/Supplemental/Avenir Next.ttc",
        "/System/Library/Fonts/Supplemental/Helvetica.ttc",
        "/Library/Fonts/Arial Unicode.ttf",
        "/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf" if bold else "/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf",
    ]
    for candidate in candidates:
        if Path(candidate).exists():
            try:
                return ImageFont.truetype(candidate, size=size)
            except Exception:
                continue
    return ImageFont.load_default()


class ImageProvider:
    def __init__(self, output_root: Path) -> None:
        self.output_root = Path(output_root)
        self.api_key = os.getenv("BYTEPLUS_API_KEY") or os.getenv("ARK_API_KEY")
        self.base_url = os.getenv("BYTEPLUS_BASE_URL", "https://ark.ap-southeast.bytepluses.com/api/v3")
        self.model = os.getenv("BYTEPLUS_IMAGE_MODEL", "seedream-5-0-260128")
        self.enable_live = os.getenv("AUTOSIM_ENABLE_LIVE", "0") == "1" and bool(self.api_key)
        self.client = OpenAI(base_url=self.base_url, api_key=self.api_key) if self.enable_live else None

    def render_storyboard(
        self,
        spec: ScenarioSpec,
        frames: List[StoryboardFrame],
        output_dir: Path,
    ) -> List[StoryboardFrame]:
        output_dir.mkdir(parents=True, exist_ok=True)
        rendered_frames: List[StoryboardFrame] = []
        for frame in frames:
            frame_path = output_dir / f"frame_{frame.index}.png"
            try:
                if self.client:
                    self._render_live_frame(frame, frame_path)
                else:
                    self._render_mock_frame(spec, frame, frame_path)
            except Exception:
                self._render_mock_frame(spec, frame, frame_path)
            frame.render_path = str(frame_path)
            rendered_frames.append(frame)
        return rendered_frames

    def _render_live_frame(self, frame: StoryboardFrame, output_path: Path) -> None:
        response = self.client.images.generate(
            model=self.model,
            prompt=frame.image_prompt,
            size="2K",
            response_format="url",
            extra_body={"watermark": False},
        )
        image_url = response.data[0].url
        # TODO: replace the download logic with the official BytePlus Seedream asset flow if signed URLs or file APIs are required.
        image_bytes = requests.get(image_url, timeout=60).content
        output_path.write_bytes(image_bytes)

    def _render_mock_frame(self, spec: ScenarioSpec, frame: StoryboardFrame, output_path: Path) -> None:
        width, height = 1280, 720
        image = Image.new("RGB", (width, height), "black")
        draw = ImageDraw.Draw(image, "RGBA")

        palette = self._palette_for(spec.scenario_key)
        complexity = max(0, len(spec.version_notes) - 1)
        self._draw_gradient(image, palette[0], palette[1])
        self._draw_scene_background(draw, spec, width, height, palette, frame.index, complexity)
        self._draw_minimal_hud(draw, width, height, spec, frame)

        image = image.filter(ImageFilter.SMOOTH_MORE)
        output_path.parent.mkdir(parents=True, exist_ok=True)
        image.save(output_path)

    def _palette_for(self, scenario_key: str) -> Tuple[Tuple[int, int, int], Tuple[int, int, int], Tuple[int, int, int]]:
        palettes = {
            "car_accident_night": ((13, 24, 40), (7, 55, 88), (250, 92, 92)),
            "warehouse_fire": ((26, 18, 12), (101, 46, 16), (245, 126, 63)),
            "public_collapse": ((16, 31, 36), (24, 92, 102), (239, 180, 88)),
        }
        return palettes.get(scenario_key, ((18, 24, 42), (58, 71, 112), (245, 126, 63)))

    def _draw_gradient(self, image: Image.Image, top: tuple[int, int, int], bottom: tuple[int, int, int]) -> None:
        draw = ImageDraw.Draw(image)
        width, height = image.size
        for y in range(height):
            ratio = y / max(height - 1, 1)
            color = tuple(int(top[idx] + (bottom[idx] - top[idx]) * ratio) for idx in range(3))
            draw.line((0, y, width, y), fill=color)

    def _draw_scene_background(
        self,
        draw: ImageDraw.ImageDraw,
        spec: ScenarioSpec,
        width: int,
        height: int,
        palette: tuple[tuple[int, int, int], tuple[int, int, int], tuple[int, int, int]],
        frame_index: int,
        complexity: int,
    ) -> None:
        accent = palette[2]
        if spec.scenario_key == "car_accident_night":
            self._draw_car_accident_scene(draw, width, height, accent, frame_index, complexity)
        elif spec.scenario_key == "warehouse_fire":
            self._draw_warehouse_scene(draw, width, height, accent, frame_index, complexity)
        else:
            self._draw_public_collapse_scene(draw, width, height, accent, frame_index, complexity)

        draw.ellipse((width - 280, 40, width - 30, 290), fill=(*accent, 55))
        draw.ellipse((width - 250, 70, width - 60, 260), fill=(*accent, 35))

    def _draw_minimal_hud(
        self,
        draw: ImageDraw.ImageDraw,
        width: int,
        height: int,
        spec: ScenarioSpec,
        frame: StoryboardFrame,
    ) -> None:
        font_small = _load_font(18, bold=False)
        font_label = _load_font(22, bold=True)
        font_meta = _load_font(18, bold=False)

        draw.rounded_rectangle((38, 28, 252, 72), radius=18, fill=(8, 10, 20, 120), outline=(255, 255, 255, 28))
        draw.text((56, 41), "AUTO-SIM AGENT", font=font_label, fill=(244, 242, 236))

        draw.rounded_rectangle((width - 170, 28, width - 38, 70), radius=18, fill=(8, 10, 20, 120), outline=(255, 255, 255, 28))
        draw.text((width - 150, 41), f"T+{frame.timecode}", font=font_label, fill=(246, 205, 143))

        draw.rounded_rectangle((42, height - 78, 260, height - 30), radius=20, fill=(8, 10, 20, 110), outline=(255, 255, 255, 26))
        draw.text((58, height - 63), frame.title, font=font_meta, fill=(232, 237, 244))

    def _draw_car_accident_scene(
        self,
        draw: ImageDraw.ImageDraw,
        width: int,
        height: int,
        accent: tuple[int, int, int],
        frame_index: int,
        complexity: int,
    ) -> None:
        draw.rectangle((0, 0, width, height), fill=(10, 14, 22, 80))
        draw.rectangle((0, 250, width, 520), fill=(35, 39, 49, 240))
        draw.rectangle((420, 0, 860, height), fill=(39, 43, 54, 215))
        for y in (315, 450):
            for x in range(0, width, 120):
                draw.line((x, y, x + 60, y), fill=(235, 212, 126, 160), width=6)
        for y in range(0, height, 120):
            draw.line((640, y, 640, y + 60), fill=(235, 212, 126, 160), width=6)
        for x in range(390, 890, 44):
            draw.line((x, 235, x + 20, 235), fill=(240, 240, 242, 160), width=5)
            draw.line((x, 535, x + 20, 535), fill=(240, 240, 242, 160), width=5)

        self._draw_vehicle(draw, 430, 350, 250, 125, (58, 66, 84), damage=True)
        if frame_index >= 3:
            self._draw_vehicle(draw, 760, 290, 240, 118, (70, 78, 92), damage=complexity > 0)
        if frame_index >= 4:
            self._draw_vehicle(draw, 210, 455, 230, 98, (230, 235, 242), emergency=True)

        self._draw_fuel_spill(draw, 705, 462, 120 + frame_index * 20 + complexity * 20)
        self._draw_debris(draw, [(708, 414), (764, 432), (790, 396), (848, 445), (920, 420)], frame_index + 2 + complexity)
        self._draw_path(draw, [(80, 480), (370, 480), (520, 438), (630, 438)], (76, 220, 183, 170), width=10)
        if frame_index >= 3:
            self._draw_path(draw, [(640, 438), (840, 438), (1080, 350)], (255, 120, 92, 180), width=10)
            self._draw_barrier(draw, (692, 470, 918, 528))

        fire_level = max(0, frame_index - 2 + complexity)
        if fire_level > 0:
            self._draw_smoke(draw, 592, 340, 150 + fire_level * 18, 36 + fire_level * 14, drift=-25)
            self._draw_fire(draw, 585, 410, 18 + fire_level * 7, 80 + fire_level * 16)

        mist_alpha = min(14 + frame_index * 10 + complexity * 10, 92)
        draw.ellipse((230, 120, 980, 620), fill=(210, 220, 236, mist_alpha))
        self._draw_headlight_glow(draw, (210, 430), 110)
        self._draw_headlight_glow(draw, (1010, 335), 125 + frame_index * 10)

        actor_positions = [(250, 560), (360, 560)]
        if frame_index >= 4:
            actor_positions.extend([(512, 512), (880, 520)])
        if complexity > 0 and frame_index >= 3:
            actor_positions.append((768, 540))
        for idx, pos in enumerate(actor_positions):
            self._draw_person(draw, pos[0], pos[1], scale=0.95, color=(236, 242, 246, 220), accent=(244, 126, 88, 210 if idx == 0 else 180))

        if frame_index >= 2:
            draw.rounded_rectangle((58, 452, 160, 562), radius=18, fill=(52, 58, 76, 205))
            draw.ellipse((52, 476, 124, 566), fill=(242, 194, 92, 120))

    def _draw_warehouse_scene(
        self,
        draw: ImageDraw.ImageDraw,
        width: int,
        height: int,
        accent: tuple[int, int, int],
        frame_index: int,
        complexity: int,
    ) -> None:
        draw.rectangle((0, 0, width, height), fill=(26, 18, 12, 120))
        draw.rectangle((0, 120, width, height), fill=(62, 49, 36, 130))
        draw.polygon([(0, 120), (width, 120), (width, 90), (0, 150)], fill=(78, 68, 56, 120))
        for x in (100, 270, 930, 1100):
            draw.rectangle((x, 160, x + 90, 580), fill=(88, 68, 52, 235))
            for shelf_y in range(220, 560, 90):
                draw.line((x, shelf_y, x + 90, shelf_y), fill=(146, 110, 72, 200), width=5)
        draw.rectangle((390, 180, 860, 590), fill=(74, 61, 44, 95))
        draw.rectangle((995, 172, 1170, 305), fill=(54, 40, 28, 240))
        draw.rounded_rectangle((1125, 190, 1230, 270), radius=18, fill=(42, 148, 94, 230))
        draw.text((1148, 216), "EXIT", font=_load_font(22, bold=True), fill=(235, 244, 240))

        primary_path = [(150, 520), (410, 520), (860, 520), (1136, 230)]
        alternate_path = [(150, 520), (390, 420), (620, 345), (990, 230)]
        self._draw_path(draw, primary_path, (96, 220, 163, 190), width=12)

        fire_level = frame_index + complexity
        self._draw_fire(draw, 1080, 318, 22 + fire_level * 7, 82 + fire_level * 14)
        if frame_index >= 4 and complexity > 0:
            self._draw_fire(draw, 930, 402, 20 + complexity * 8, 80 + complexity * 14)

        smoke_alpha = min(24 + frame_index * 13 + complexity * 15, 160)
        self._draw_smoke(draw, 1060, 230, 180 + fire_level * 20, smoke_alpha, drift=-80)
        self._draw_smoke(draw, 930, 170, 300 + fire_level * 18, max(smoke_alpha - 8, 24), drift=-140)
        visibility_alpha = min(8 + max(frame_index - 1, 0) * 16 + complexity * 16, 136)
        draw.rectangle((0, 110, width, 630), fill=(126, 126, 126, visibility_alpha))
        self._draw_fire(draw, 1080, 318, 16 + fire_level * 5, 72 + fire_level * 10)

        forklift_x = 520 + min(frame_index, 3) * 46
        if frame_index >= 2:
            self._draw_forklift(draw, forklift_x, 468)
            self._draw_barrier(draw, (forklift_x - 10, 500, forklift_x + 190, 548))
        if frame_index >= 3:
            self._draw_debris(draw, [(990, 262), (1040, 290), (1090, 315), (950, 340)], 8 + complexity * 2)
            self._draw_path(draw, alternate_path, (248, 176, 64, 200), width=10)
        if frame_index >= 4:
            self._draw_barrier(draw, (1040, 205, 1182, 270))
            self._draw_cross(draw, 1125, 230, 44, (255, 102, 86, 220))
        if complexity > 0 and frame_index >= 4:
            self._draw_barrier(draw, (755, 350, 900, 410))

        actors = [(200, 540), (292, 520), (388, 495), (480, 470)]
        if frame_index >= 3:
            actors.append((842, 374))
        if frame_index >= 4:
            actors.append((690, 470))
        if complexity > 0 and frame_index >= 3:
            actors.append((935, 470))
        for idx, pos in enumerate(actors):
            blocked = complexity > 0 and frame_index >= 4 and idx >= len(actors) - 2
            self._draw_person(draw, pos[0], pos[1], scale=0.92, color=(238, 242, 246, 220), accent=(246, 143, 70, 210), blocked=blocked)

    def _draw_public_collapse_scene(
        self,
        draw: ImageDraw.ImageDraw,
        width: int,
        height: int,
        accent: tuple[int, int, int],
        frame_index: int,
        complexity: int,
    ) -> None:
        draw.rectangle((0, 0, width, height), fill=(12, 22, 28, 70))
        draw.rectangle((0, 180, width, height), fill=(46, 66, 70, 125))
        for x in range(0, width, 110):
            draw.line((x, 180, x, height), fill=(230, 240, 242, 28), width=2)
        for y in range(220, height, 80):
            draw.line((0, y, width, y), fill=(230, 240, 242, 24), width=2)
        draw.rounded_rectangle((110, 220, 270, 520), radius=18, fill=(62, 82, 88, 220))
        draw.rounded_rectangle((950, 180, 1125, 345), radius=20, fill=(74, 98, 104, 195))
        draw.rounded_rectangle((1040, 212, 1130, 295), radius=18, fill=(56, 134, 108, 205))
        draw.text((1062, 242), "AED", font=_load_font(24, bold=True), fill=(232, 244, 238))

        self._draw_spill(draw, 586, 520, 95 + frame_index * 10)
        if frame_index >= 3:
            self._draw_barrier(draw, (930, 330, 1120, 390))
        self._draw_path(draw, [(1030, 250), (870, 340), (720, 415), (620, 500)], (86, 220, 168, 180), width=9)
        if frame_index >= 3:
            self._draw_path(draw, [(1030, 250), (900, 280), (780, 305), (720, 415)], (252, 178, 72, 180), width=9)
        if complexity > 0 and frame_index >= 4:
            self._draw_cross(draw, 1026, 360, 36, (255, 100, 88, 220))

        crowd_positions = [(390, 490), (470, 460), (540, 505), (640, 460), (720, 492)]
        extra_positions = [(305, 448), (808, 448), (884, 490), (560, 412)]
        for pos in crowd_positions[: min(len(crowd_positions), 2 + frame_index)]:
            self._draw_person(draw, pos[0], pos[1], scale=0.95, color=(242, 184, 100, 200), accent=(239, 180, 88, 220))
        for pos in extra_positions[: max(0, frame_index - 3 + complexity)]:
            self._draw_person(draw, pos[0], pos[1], scale=0.9, color=(242, 184, 100, 165), accent=(239, 180, 88, 180), blocked=frame_index >= 4)

        self._draw_person(draw, 606, 532, scale=1.06, color=(238, 242, 246, 210), accent=(224, 122, 92, 220), blocked=True)
        if frame_index >= 4:
            self._draw_person(draw, 738, 528, scale=0.98, color=(238, 242, 246, 220), accent=(96, 196, 170, 220))

        occlusion_alpha = min(55 + frame_index * 22 + complexity * 14, 170)
        draw.ellipse((260, 320, 940, 620), fill=(205, 214, 220, occlusion_alpha))

    def _draw_vehicle(
        self,
        draw: ImageDraw.ImageDraw,
        x: int,
        y: int,
        w: int,
        h: int,
        color: tuple[int, int, int],
        *,
        damage: bool = False,
        emergency: bool = False,
    ) -> None:
        draw.rounded_rectangle((x, y, x + w, y + h), radius=30, fill=(*color, 245), outline=(220, 224, 230, 80), width=3)
        draw.rounded_rectangle((x + 38, y + 24, x + w - 38, y + h - 26), radius=20, fill=(26, 34, 46, 190))
        for wheel_x in (x + 34, x + w - 70):
            draw.ellipse((wheel_x, y + h - 10, wheel_x + 44, y + h + 34), fill=(18, 18, 20, 235))
        if damage:
            draw.polygon([(x + w - 34, y + 8), (x + w + 10, y + 32), (x + w - 26, y + 70)], fill=(150, 164, 180, 170))
            draw.line((x + w - 70, y + 18, x + w - 6, y + 64), fill=(255, 184, 130, 200), width=5)
        if emergency:
            draw.rectangle((x + 76, y + 8, x + 116, y + 24), fill=(250, 82, 82, 220))
            draw.rectangle((x + 118, y + 8, x + 158, y + 24), fill=(82, 152, 250, 220))

    def _draw_person(
        self,
        draw: ImageDraw.ImageDraw,
        x: int,
        y: int,
        *,
        scale: float = 1.0,
        color: tuple[int, int, int, int] = (236, 242, 246, 220),
        accent: tuple[int, int, int, int] = (244, 126, 88, 210),
        blocked: bool = False,
    ) -> None:
        head_r = int(11 * scale)
        body_h = int(32 * scale)
        draw.ellipse((x - head_r, y - body_h - head_r, x + head_r, y - body_h + head_r), fill=color)
        draw.line((x, y - body_h + head_r, x, y), fill=color, width=max(3, int(5 * scale)))
        draw.line((x, y - body_h // 2, x - int(16 * scale), y - int(10 * scale)), fill=color, width=max(2, int(4 * scale)))
        draw.line((x, y - body_h // 2, x + int(16 * scale), y - int(10 * scale)), fill=color, width=max(2, int(4 * scale)))
        draw.line((x, y, x - int(15 * scale), y + int(20 * scale)), fill=color, width=max(2, int(4 * scale)))
        draw.line((x, y, x + int(15 * scale), y + int(20 * scale)), fill=color, width=max(2, int(4 * scale)))
        draw.ellipse((x - int(16 * scale), y - int(18 * scale), x + int(16 * scale), y + int(10 * scale)), outline=accent, width=max(2, int(3 * scale)))
        if blocked:
            self._draw_cross(draw, x, y - int(12 * scale), int(18 * scale), (255, 110, 88, 200))

    def _draw_fire(self, draw: ImageDraw.ImageDraw, x: int, y: int, size: int, glow_alpha: int) -> None:
        draw.ellipse((x - size * 2, y - size * 2, x + size * 2, y + size * 2), fill=(255, 126, 72, min(glow_alpha, 200)))
        flame_points = [
            [(x, y - size * 2), (x - size, y), (x, y + size), (x + size, y)],
            [(x - size, y - size), (x - size * 1.6, y + size * 0.6), (x - size * 0.3, y + size * 1.4), (x, y + size * 0.2)],
            [(x + size, y - size), (x + size * 0.1, y + size * 0.2), (x + size * 1.5, y + size * 1.2), (x + size * 1.8, y - size * 0.2)],
        ]
        for points in flame_points:
            draw.polygon(points, fill=(255, 108, 68, 235))
        inner = [
            (x, y - size * 1.2),
            (x - size * 0.55, y + size * 0.2),
            (x, y + size * 0.85),
            (x + size * 0.55, y + size * 0.2),
        ]
        draw.polygon(inner, fill=(255, 214, 120, 230))

    def _draw_smoke(
        self,
        draw: ImageDraw.ImageDraw,
        x: int,
        y: int,
        radius: int,
        alpha: int,
        *,
        drift: int = -40,
    ) -> None:
        blobs = [
            (x - radius * 0.6, y - radius * 0.2, radius * 0.8),
            (x, y - radius * 0.45, radius),
            (x + radius * 0.55, y - radius * 0.1, radius * 0.72),
            (x - radius * 0.15 + drift * 0.2, y - radius * 0.82, radius * 0.9),
        ]
        for cx, cy, r in blobs:
            draw.ellipse((cx - r, cy - r, cx + r, cy + r), fill=(138, 138, 144, alpha))

    def _draw_barrier(self, draw: ImageDraw.ImageDraw, rect: tuple[int, int, int, int]) -> None:
        x1, y1, x2, y2 = rect
        draw.rounded_rectangle(rect, radius=12, fill=(68, 54, 40, 220), outline=(248, 196, 82, 200), width=3)
        stripe_width = 22
        for offset in range(x1 - 30, x2 + 30, stripe_width):
            draw.polygon(
                [(offset, y2), (offset + 12, y2), (offset + 42, y1), (offset + 30, y1)],
                fill=(248, 196, 82, 180),
            )

    def _draw_debris(self, draw: ImageDraw.ImageDraw, points: list[tuple[int, int]], pieces: int) -> None:
        for idx in range(pieces):
            px, py = points[idx % len(points)]
            dx = (idx % 3) * 18
            dy = (idx % 2) * 12
            draw.polygon(
                [(px + dx, py + dy), (px + dx + 16, py + dy + 6), (px + dx + 6, py + dy + 22)],
                fill=(138, 142, 150, 190),
            )

    def _draw_path(
        self,
        draw: ImageDraw.ImageDraw,
        points: list[tuple[int, int]],
        color: tuple[int, int, int, int],
        *,
        width: int = 8,
    ) -> None:
        draw.line(points, fill=color, width=width, joint="curve")
        end_x, end_y = points[-1]
        draw.polygon([(end_x, end_y), (end_x - 22, end_y - 10), (end_x - 18, end_y + 16)], fill=color)

    def _draw_headlight_glow(self, draw: ImageDraw.ImageDraw, center: tuple[int, int], radius: int) -> None:
        x, y = center
        draw.ellipse((x - radius, y - radius * 0.5, x + radius, y + radius * 0.5), fill=(255, 246, 184, 70))

    def _draw_fuel_spill(self, draw: ImageDraw.ImageDraw, x: int, y: int, width: int) -> None:
        draw.ellipse((x - width, y - 28, x + width, y + 34), fill=(76, 96, 120, 130))
        draw.ellipse((x - width * 0.7, y - 16, x + width * 0.7, y + 18), fill=(132, 164, 192, 70))

    def _draw_forklift(self, draw: ImageDraw.ImageDraw, x: int, y: int) -> None:
        draw.rounded_rectangle((x, y, x + 160, y + 70), radius=16, fill=(216, 142, 62, 235))
        draw.rounded_rectangle((x + 48, y - 55, x + 122, y + 18), radius=12, fill=(196, 124, 52, 235))
        draw.rectangle((x + 128, y - 45, x + 138, y + 45), fill=(52, 52, 56, 240))
        draw.rectangle((x + 138, y + 24, x + 195, y + 34), fill=(52, 52, 56, 240))
        for wheel_x in (x + 24, x + 108):
            draw.ellipse((wheel_x, y + 52, wheel_x + 36, y + 88), fill=(28, 28, 32, 240))

    def _draw_cross(self, draw: ImageDraw.ImageDraw, x: int, y: int, radius: int, color: tuple[int, int, int, int]) -> None:
        draw.line((x - radius, y - radius, x + radius, y + radius), fill=color, width=6)
        draw.line((x - radius, y + radius, x + radius, y - radius), fill=color, width=6)

    def _draw_spill(self, draw: ImageDraw.ImageDraw, x: int, y: int, width: int) -> None:
        draw.ellipse((x - width, y - 28, x + width, y + 36), fill=(76, 122, 148, 120))
        draw.ellipse((x - width * 0.7, y - 16, x + width * 0.4, y + 18), fill=(184, 220, 235, 60))
