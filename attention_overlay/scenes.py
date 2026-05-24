from __future__ import annotations

from collections.abc import Mapping
from dataclasses import dataclass
import math
import random

from .config import AppConfig, BezierPath, OverlayObject, PathPoint, ScenePath, default_object_for_scene, default_scene_path, scene_path_to_bezier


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
    asset_path: str | None = None
    object_id: str | None = None
    particle_index: int = 0


def opacity_value(level: str) -> float:
    return OPACITY_VALUES.get(level, OPACITY_VALUES["medium"])


def _profile(intensity: str) -> dict[str, float]:
    return INTENSITY_PROFILES.get(intensity, INTENSITY_PROFILES["medium"])


def config_drawables(config: AppConfig, elapsed_s: float, width: int, height: int) -> list[Drawable]:
    return object_drawables(config.objects, elapsed_s, width, height, config.intensity, config.opacity)


def object_drawables(
    objects: tuple[OverlayObject, ...],
    elapsed_s: float,
    width: int,
    height: int,
    intensity: str = "medium",
    global_opacity: str = "medium",
) -> list[Drawable]:
    if width <= 0 or height <= 0:
        return []
    drawables: list[Drawable] = []
    for index, obj in enumerate(objects):
        if not obj.enabled:
            continue
        drawables.extend(drawables_for_object(obj, elapsed_s + index * 0.55, width, height, intensity, global_opacity))
    return drawables


def drawables_for_object(
    obj: OverlayObject,
    elapsed_s: float,
    width: int,
    height: int,
    intensity: str = "medium",
    global_opacity: str = "medium",
) -> list[Drawable]:
    profile = _profile(intensity)
    count = _object_count(obj.kind, profile)
    drawables: list[Drawable] = []
    for particle_index in range(count):
        rng = random.Random(f"{obj.id}:{particle_index}")
        speed = max(0.05, obj.speed * profile["speed"])
        period = (8.0 + rng.random() * 6.0) / speed
        offset = rng.random() * period if count > 1 else 0.0
        progress = ((elapsed_s + offset) % period) / period
        size_jitter = 0.75 + rng.random() * 0.55 if count > 1 else 1.0
        size = obj.size * profile["scale"] * size_jitter
        x, y = bezier_position(obj.path, progress, width, height, size)
        phase = elapsed_s * speed + particle_index
        x, y, rotation, alpha_factor = apply_motion(obj, progress, phase, x, y, profile["amp"])
        base_alpha = obj.opacity * opacity_value(global_opacity)
        alpha = max(0.0, min(1.0, base_alpha * alpha_factor))
        drawables.append(
            Drawable(
                obj.kind,
                x,
                y,
                size,
                alpha,
                rotation=rotation,
                phase=phase,
                asset_path=obj.asset_path,
                object_id=obj.id,
                particle_index=particle_index,
            )
        )
    return drawables


def apply_motion(
    obj: OverlayObject,
    progress: float,
    phase: float,
    x: float,
    y: float,
    amp: float,
) -> tuple[float, float, float, float]:
    wobble = amp * obj.wobble
    rotation = 0.0
    alpha_factor = 1.0

    if obj.motion == "float":
        x += math.sin(phase * 1.15) * wobble * 0.35
        y += math.cos(phase * 0.9) * wobble * 0.25
        alpha_factor = 0.55 + 0.45 * math.sin(progress * math.pi)
    elif obj.motion == "shake":
        x += math.sin(phase * 4.3) * wobble * 0.18
        y += math.cos(phase * 5.1) * wobble * 0.14
    elif obj.motion == "roll":
        y -= abs(math.sin(phase * 2.7)) * wobble * 0.35
        rotation = progress * 720.0 * obj.rotation
    elif obj.motion == "sway":
        y += math.sin(phase * 3.5) * wobble * 0.25
    elif obj.motion == "twinkle":
        rotation = (phase * 45.0 * obj.rotation) % 360.0
        alpha_factor = 0.35 + 0.65 * abs(math.sin(phase * 2.2))

    return x, y, rotation, alpha_factor


def bezier_position(path: BezierPath, progress: float, width: int, height: int, size: float) -> tuple[float, float]:
    margin = max(12.0, size * 0.5)
    point = bezier_point(path, max(0.0, min(1.0, progress)))
    return margin + point.x * max(1.0, width - margin * 2.0), margin + point.y * max(1.0, height - margin * 2.0)


def bezier_point(path: BezierPath, progress: float) -> PathPoint:
    t = max(0.0, min(1.0, progress))
    inv = 1.0 - t
    return PathPoint(
        inv**3 * path.start.x + 3.0 * inv**2 * t * path.control1.x + 3.0 * inv * t**2 * path.control2.x + t**3 * path.end.x,
        inv**3 * path.start.y + 3.0 * inv**2 * t * path.control1.y + 3.0 * inv * t**2 * path.control2.y + t**3 * path.end.y,
    )


def scene_drawables(
    scene: str,
    elapsed_s: float,
    width: int,
    height: int,
    intensity: str,
    opacity: str,
    path: ScenePath | str | None = None,
) -> list[Drawable]:
    if width <= 0 or height <= 0:
        return []
    scene_path = _resolve_path(scene, path)
    obj = default_object_for_scene(scene, scene_path)
    return drawables_for_object(obj, elapsed_s, width, height, intensity, opacity)


def multi_scene_drawables(
    scenes: tuple[str, ...],
    elapsed_s: float,
    width: int,
    height: int,
    intensity: str,
    opacity: str,
    scene_paths: Mapping[str, ScenePath] | str | None = None,
) -> list[Drawable]:
    objects: list[OverlayObject] = []
    counts: dict[str, int] = {}
    for scene in scenes:
        counts[scene] = counts.get(scene, 0) + 1
        path = scene_paths.get(scene) if isinstance(scene_paths, Mapping) else scene_paths
        scene_path = _resolve_path(scene, path)
        objects.append(default_object_for_scene(scene, scene_path, counts[scene]))
    return object_drawables(tuple(objects), elapsed_s, width, height, intensity, opacity)


def _resolve_path(scene: str, path: ScenePath | str | None) -> ScenePath:
    if isinstance(path, ScenePath):
        return path
    return default_scene_path(scene, path == "reverse")


def _object_count(kind: str, profile: dict[str, float]) -> int:
    if kind == "bubble":
        return int(profile["count"])
    if kind == "star":
        return max(1, int(profile["count"] * 0.8))
    if kind == "heart":
        return max(1, int(profile["count"] * 0.7))
    return 1


def path_to_scene_path(path: BezierPath) -> ScenePath:
    return ScenePath(_nearest_point_name(path.start), _nearest_point_name(path.end))


def _nearest_point_name(point: PathPoint) -> str:
    candidates = {
        "top_left": (0.0, 0.0),
        "top_center": (0.5, 0.0),
        "top_right": (1.0, 0.0),
        "right_center": (1.0, 0.5),
        "bottom_right": (1.0, 1.0),
        "bottom_center": (0.5, 1.0),
        "bottom_left": (0.0, 1.0),
        "left_center": (0.0, 0.5),
    }
    return min(candidates, key=lambda name: (point.x - candidates[name][0]) ** 2 + (point.y - candidates[name][1]) ** 2)


def scene_path_position(path: ScenePath, progress: float, width: int, height: int, size: float) -> tuple[float, float]:
    return bezier_position(scene_path_to_bezier(path), progress, width, height, size)
