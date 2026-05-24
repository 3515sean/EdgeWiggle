from __future__ import annotations

from dataclasses import dataclass
import math
import random


INTENSITY_PROFILES = {
    "low": {"speed": 0.65, "amp": 8.0, "scale": 0.82, "count": 7},
    "medium": {"speed": 1.0, "amp": 14.0, "scale": 1.0, "count": 11},
    "high": {"speed": 1.45, "amp": 22.0, "scale": 1.16, "count": 16},
}

OPACITY_VALUES = {
    "low": 0.35,
    "medium": 0.55,
    "high": 0.78,
}


@dataclass(frozen=True)
class Drawable:
    kind: str
    x: float
    y: float
    size: float
    alpha: float
    rotation: float = 0.0
    phase: float = 0.0


def opacity_value(level: str) -> float:
    return OPACITY_VALUES.get(level, OPACITY_VALUES["medium"])


def _profile(intensity: str) -> dict[str, float]:
    return INTENSITY_PROFILES.get(intensity, INTENSITY_PROFILES["medium"])


def scene_drawables(
    scene: str,
    elapsed_s: float,
    width: int,
    height: int,
    intensity: str,
    opacity: str,
    direction: str = "forward",
) -> list[Drawable]:
    if width <= 0 or height <= 0:
        return []
    if scene == "bubble_drift":
        return bubble_drift(elapsed_s, width, height, intensity, opacity, direction)
    if scene == "seal_roll_bottom":
        return seal_roll_bottom(elapsed_s, width, height, intensity, opacity, direction)
    return cat_walk_top(elapsed_s, width, height, intensity, opacity, direction)


def multi_scene_drawables(
    scenes: tuple[str, ...],
    elapsed_s: float,
    width: int,
    height: int,
    intensity: str,
    opacity: str,
    direction: str = "forward",
) -> list[Drawable]:
    drawables: list[Drawable] = []
    for index, scene in enumerate(scenes):
        scene_time = elapsed_s + index * 1.35
        drawables.extend(scene_drawables(scene, scene_time, width, height, intensity, opacity, direction))
    return drawables


def cat_walk_top(
    elapsed_s: float,
    width: int,
    height: int,
    intensity: str,
    opacity: str,
    direction: str = "forward",
) -> list[Drawable]:
    profile = _profile(intensity)
    size = 44.0 * profile["scale"]
    margin = max(12.0, size * 0.35)
    travel = width + size * 2
    period = max(7.0, 12.0 / profile["speed"])
    progress = (elapsed_s % period) / period
    if direction == "reverse":
        x = -size + progress * travel
    else:
        x = width + size - progress * travel
    y = margin + math.sin(elapsed_s * 4.3 * profile["speed"]) * profile["amp"] * 0.35
    phase = (elapsed_s * 8.0 * profile["speed"]) % (math.tau)
    return [Drawable("cat", x, y, size, opacity_value(opacity), phase=phase)]


def bubble_drift(
    elapsed_s: float,
    width: int,
    height: int,
    intensity: str,
    opacity: str,
    direction: str = "forward",
) -> list[Drawable]:
    profile = _profile(intensity)
    count = int(profile["count"])
    base_alpha = opacity_value(opacity)
    drawables: list[Drawable] = []
    for index in range(count):
        rng = random.Random(index)
        period = (9.0 + rng.random() * 5.5) / profile["speed"]
        progress = ((elapsed_s + rng.random() * period) % period) / period
        if direction == "reverse":
            progress = 1.0 - progress
        size = (18.0 + rng.random() * 30.0) * profile["scale"]
        wobble = math.sin(elapsed_s * (1.4 + rng.random()) + index) * profile["amp"]
        x = -size + progress * (width + size * 2) + wobble * 0.45
        y = height - progress * (height + size * 1.5) + wobble * 0.25
        alpha = base_alpha * (0.45 + 0.45 * math.sin(progress * math.pi))
        drawables.append(Drawable("bubble", x, y, size, alpha, phase=progress))
    return drawables


def seal_roll_bottom(
    elapsed_s: float,
    width: int,
    height: int,
    intensity: str,
    opacity: str,
    direction: str = "forward",
) -> list[Drawable]:
    profile = _profile(intensity)
    size = 56.0 * profile["scale"]
    travel = width + size * 2
    period = max(8.0, 14.0 / profile["speed"])
    progress = (elapsed_s % period) / period
    if direction == "reverse":
        progress = 1.0 - progress
    x = -size + progress * travel
    floor_y = height - size * 0.72
    hop = abs(math.sin(elapsed_s * 2.7 * profile["speed"])) * profile["amp"] * 0.38
    rotation = (progress * 720.0) % 360.0
    if direction == "reverse":
        rotation *= -1
    return [Drawable("seal", x, floor_y - hop, size, opacity_value(opacity), rotation=rotation)]
