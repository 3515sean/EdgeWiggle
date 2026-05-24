from __future__ import annotations

from dataclasses import asdict, dataclass, field
from datetime import datetime
import json
from pathlib import Path
from tempfile import NamedTemporaryFile
from typing import Any
from uuid import uuid4


SCENES = ("cat_walk_top", "bubble_drift", "seal_roll_bottom", "fish_swim", "star_twinkle", "heart_float")
KINDS = ("cat", "bubble", "seal", "fish", "star", "heart", "image")
MOTIONS = ("float", "shake", "roll", "sway", "twinkle", "none")
LEVELS = ("low", "medium", "high")
MONITOR_MODES = ("all", "primary")
PATH_POINTS = (
    "top_left",
    "top_center",
    "top_right",
    "right_center",
    "bottom_right",
    "bottom_center",
    "bottom_left",
    "left_center",
)


@dataclass(frozen=True)
class ScenePath:
    start: str
    end: str

    def reversed(self) -> "ScenePath":
        return ScenePath(self.end, self.start)


@dataclass(frozen=True)
class PathPoint:
    x: float
    y: float


@dataclass(frozen=True)
class BezierPath:
    start: PathPoint
    control1: PathPoint
    control2: PathPoint
    end: PathPoint


@dataclass(frozen=True)
class OverlayObject:
    id: str
    name: str
    kind: str
    asset_path: str | None
    enabled: bool
    path: BezierPath
    motion: str
    size: float
    opacity: float
    speed: float
    wobble: float = 1.0
    rotation: float = 1.0


DEFAULT_SCENE_PATHS = {
    "cat_walk_top": ScenePath("top_right", "top_left"),
    "bubble_drift": ScenePath("bottom_left", "top_right"),
    "seal_roll_bottom": ScenePath("bottom_left", "bottom_right"),
    "fish_swim": ScenePath("bottom_left", "bottom_right"),
    "star_twinkle": ScenePath("top_left", "top_right"),
    "heart_float": ScenePath("left_center", "right_center"),
}

SCENE_DEFAULTS = {
    "cat_walk_top": {"name": "Cat", "kind": "cat", "motion": "shake", "size": 44.0},
    "bubble_drift": {"name": "Bubbles", "kind": "bubble", "motion": "float", "size": 32.0},
    "seal_roll_bottom": {"name": "Seal", "kind": "seal", "motion": "roll", "size": 56.0},
    "fish_swim": {"name": "Fish", "kind": "fish", "motion": "sway", "size": 48.0},
    "star_twinkle": {"name": "Star", "kind": "star", "motion": "twinkle", "size": 30.0},
    "heart_float": {"name": "Heart", "kind": "heart", "motion": "float", "size": 30.0},
}


@dataclass(frozen=True)
class AppConfig:
    enabled: bool = True
    objects: tuple[OverlayObject, ...] = field(default_factory=lambda: tuple(default_object_for_scene(scene) for scene in SCENES))
    monitor_mode: str = "all"
    intensity: str = "medium"
    opacity: str = "medium"

    def to_dict(self) -> dict[str, Any]:
        return asdict(self)

    @property
    def scenes(self) -> tuple[str, ...]:
        return tuple(_scene_for_kind(obj.kind) for obj in self.objects)

    @property
    def scene(self) -> str:
        return self.scenes[0] if self.scenes else "cat_walk_top"

    @property
    def scene_paths(self) -> dict[str, ScenePath]:
        paths = {scene: default_scene_path(scene) for scene in SCENES}
        for obj in self.objects:
            paths[_scene_for_kind(obj.kind)] = _scene_path_for_bezier(obj.path)
        return paths


def normalize_config(raw: dict[str, Any] | None) -> AppConfig:
    raw = raw or {}
    monitor_mode = raw.get("monitor_mode", AppConfig.monitor_mode)
    intensity = raw.get("intensity", AppConfig.intensity)
    opacity = raw.get("opacity", AppConfig.opacity)
    objects = normalize_objects(raw.get("objects"))
    if not objects:
        objects = migrate_legacy_objects(raw)

    return AppConfig(
        enabled=bool(raw.get("enabled", AppConfig.enabled)),
        objects=objects,
        monitor_mode=monitor_mode if monitor_mode in MONITOR_MODES else AppConfig.monitor_mode,
        intensity=intensity if intensity in LEVELS else AppConfig.intensity,
        opacity=opacity if opacity in LEVELS else AppConfig.opacity,
    )


def normalize_objects(raw_objects: object) -> tuple[OverlayObject, ...]:
    if not isinstance(raw_objects, list | tuple):
        return ()

    objects: list[OverlayObject] = []
    used_ids: set[str] = set()
    for index, raw in enumerate(raw_objects):
        if isinstance(raw, OverlayObject):
            object_id = raw.id if raw.id not in used_ids else f"{raw.id}-{uuid4().hex[:6]}"
            obj = raw if object_id == raw.id else OverlayObject(
                id=object_id,
                name=raw.name,
                kind=raw.kind,
                asset_path=raw.asset_path,
                enabled=raw.enabled,
                path=raw.path,
                motion=raw.motion,
                size=raw.size,
                opacity=raw.opacity,
                speed=raw.speed,
                wobble=raw.wobble,
                rotation=raw.rotation,
            )
            used_ids.add(obj.id)
            objects.append(obj)
            continue
        if not isinstance(raw, dict):
            continue
        obj = normalize_object(raw, index, used_ids)
        if obj:
            used_ids.add(obj.id)
            objects.append(obj)
    return tuple(objects)


def normalize_object(raw: dict[str, Any], index: int, used_ids: set[str]) -> OverlayObject | None:
    kind = raw.get("kind", "image")
    if kind not in KINDS:
        kind = "image"
    motion = raw.get("motion", "float")
    if motion not in MOTIONS:
        motion = "float"
    object_id = str(raw.get("id") or f"{kind}-{index + 1}")
    if object_id in used_ids:
        object_id = f"{object_id}-{uuid4().hex[:6]}"
    name = str(raw.get("name") or kind.title())
    asset_path = raw.get("asset_path")
    if asset_path is not None:
        asset_path = str(asset_path)
    return OverlayObject(
        id=object_id,
        name=name,
        kind=kind,
        asset_path=asset_path,
        enabled=bool(raw.get("enabled", True)),
        path=normalize_bezier_path(raw.get("path"), default_scene_path(_scene_for_kind(kind))),
        motion=motion,
        size=_float_between(raw.get("size"), 8.0, 240.0, 42.0),
        opacity=_float_between(raw.get("opacity"), 0.05, 1.0, 0.7),
        speed=_float_between(raw.get("speed"), 0.05, 5.0, 1.0),
        wobble=_float_between(raw.get("wobble"), 0.0, 5.0, 1.0),
        rotation=_float_between(raw.get("rotation"), 0.0, 5.0, 1.0),
    )


def normalize_bezier_path(raw: object, fallback_scene_path: ScenePath | None = None) -> BezierPath:
    if isinstance(raw, BezierPath):
        return BezierPath(
            start=clamp_point(raw.start),
            control1=clamp_point(raw.control1),
            control2=clamp_point(raw.control2),
            end=clamp_point(raw.end),
        )
    fallback = scene_path_to_bezier(fallback_scene_path or default_scene_path("cat_walk_top"))
    if not isinstance(raw, dict):
        return fallback

    return BezierPath(
        start=normalize_point(raw.get("start"), fallback.start),
        control1=normalize_point(raw.get("control1"), fallback.control1),
        control2=normalize_point(raw.get("control2"), fallback.control2),
        end=normalize_point(raw.get("end"), fallback.end),
    )


def normalize_point(raw: object, fallback: PathPoint) -> PathPoint:
    if isinstance(raw, PathPoint):
        return clamp_point(raw)
    if not isinstance(raw, dict):
        return fallback
    return clamp_point(PathPoint(_float_between(raw.get("x"), 0.0, 1.0, fallback.x), _float_between(raw.get("y"), 0.0, 1.0, fallback.y)))


def clamp_point(point: PathPoint) -> PathPoint:
    return PathPoint(max(0.0, min(1.0, point.x)), max(0.0, min(1.0, point.y)))


def migrate_legacy_objects(raw: dict[str, Any]) -> tuple[OverlayObject, ...]:
    scene = raw.get("scene", "cat_walk_top")
    if scene not in SCENES:
        scene = "cat_walk_top"

    raw_scenes = raw.get("scenes")
    if isinstance(raw_scenes, list | tuple):
        scenes = tuple(item for item in raw_scenes if isinstance(item, str) and item in SCENES)
    else:
        scenes = ()
    if not scenes:
        scenes = (scene,)

    reverse = raw.get("direction") == "reverse" and not isinstance(raw.get("scene_paths"), dict)
    scene_paths = normalize_scene_paths(raw.get("scene_paths"), reverse)
    counts: dict[str, int] = {}
    objects: list[OverlayObject] = []
    for scene_name in scenes:
        counts[scene_name] = counts.get(scene_name, 0) + 1
        objects.append(default_object_for_scene(scene_name, scene_paths[scene_name], counts[scene_name]))
    return tuple(objects)


def default_object_for_scene(scene: str, path: ScenePath | None = None, index: int = 1) -> OverlayObject:
    defaults = SCENE_DEFAULTS.get(scene, SCENE_DEFAULTS["cat_walk_top"])
    suffix = "" if index == 1 else f" {index}"
    return OverlayObject(
        id=f"{scene}-{index}",
        name=f"{defaults['name']}{suffix}",
        kind=str(defaults["kind"]),
        asset_path=None,
        enabled=True,
        path=scene_path_to_bezier(path or default_scene_path(scene)),
        motion=str(defaults["motion"]),
        size=float(defaults["size"]),
        opacity=0.7,
        speed=1.0,
        wobble=1.0,
        rotation=1.0,
    )


def make_material_object(asset_path: str, name: str | None = None) -> OverlayObject:
    display_name = name or Path(asset_path).stem or "Material"
    return OverlayObject(
        id=f"image-{uuid4().hex[:8]}",
        name=display_name,
        kind="image",
        asset_path=asset_path,
        enabled=True,
        path=scene_path_to_bezier(ScenePath("bottom_left", "top_right")),
        motion="float",
        size=52.0,
        opacity=0.8,
        speed=1.0,
        wobble=1.0,
        rotation=0.0,
    )


def clone_object(obj: OverlayObject) -> OverlayObject:
    return OverlayObject(
        id=f"{obj.id}-copy-{uuid4().hex[:5]}",
        name=f"{obj.name} Copy",
        kind=obj.kind,
        asset_path=obj.asset_path,
        enabled=obj.enabled,
        path=obj.path,
        motion=obj.motion,
        size=obj.size,
        opacity=obj.opacity,
        speed=obj.speed,
        wobble=obj.wobble,
        rotation=obj.rotation,
    )


def scene_path_to_bezier(path: ScenePath) -> BezierPath:
    start = point_name_to_normalized(path.start)
    end = point_name_to_normalized(path.end)
    return BezierPath(
        start=start,
        control1=PathPoint(start.x + (end.x - start.x) / 3.0, start.y + (end.y - start.y) / 3.0),
        control2=PathPoint(start.x + (end.x - start.x) * 2.0 / 3.0, start.y + (end.y - start.y) * 2.0 / 3.0),
        end=end,
    )


def point_name_to_normalized(point: str) -> PathPoint:
    mapping = {
        "top_left": PathPoint(0.0, 0.0),
        "top_center": PathPoint(0.5, 0.0),
        "top_right": PathPoint(1.0, 0.0),
        "right_center": PathPoint(1.0, 0.5),
        "bottom_right": PathPoint(1.0, 1.0),
        "bottom_center": PathPoint(0.5, 1.0),
        "bottom_left": PathPoint(0.0, 1.0),
        "left_center": PathPoint(0.0, 0.5),
    }
    return mapping.get(point, mapping["top_left"])


def default_scene_path(scene: str, reverse: bool = False) -> ScenePath:
    path = DEFAULT_SCENE_PATHS.get(scene, DEFAULT_SCENE_PATHS["cat_walk_top"])
    return path.reversed() if reverse else path


def normalize_scene_paths(raw_paths: object, reverse_defaults: bool = False) -> dict[str, ScenePath]:
    normalized = {scene: default_scene_path(scene, reverse_defaults) for scene in SCENES}
    if not isinstance(raw_paths, dict):
        return normalized

    for scene, raw_path in raw_paths.items():
        if scene not in SCENES:
            continue
        if isinstance(raw_path, ScenePath):
            start = raw_path.start
            end = raw_path.end
        elif isinstance(raw_path, dict):
            start = raw_path.get("start")
            end = raw_path.get("end")
        else:
            continue
        if start in PATH_POINTS and end in PATH_POINTS and start != end:
            normalized[scene] = ScenePath(start, end)
    return normalized


def load_config(path: Path) -> AppConfig:
    if not path.exists():
        return AppConfig()

    try:
        with path.open("r", encoding="utf-8") as fh:
            raw = json.load(fh)
        if not isinstance(raw, dict):
            raise ValueError("config root must be an object")
        return normalize_config(raw)
    except Exception:
        backup_corrupt_config(path)
        return AppConfig()


def save_config(path: Path, config: AppConfig) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    temp_dir = path.parent / ".tmp"
    temp_dir.mkdir(parents=True, exist_ok=True)
    content = json.dumps(config.to_dict(), indent=2, sort_keys=True) + "\n"
    tmp_path: Path | None = None
    try:
        with NamedTemporaryFile(
            "w",
            encoding="utf-8",
            dir=temp_dir,
            prefix=f".{path.name}.",
            suffix=".tmp",
            delete=False,
        ) as fh:
            fh.write(content)
            tmp_path = Path(fh.name)
        tmp_path.replace(path)
    finally:
        if tmp_path and tmp_path.exists():
            tmp_path.unlink(missing_ok=True)
        cleanup_config_temp_files(path)


def cleanup_config_temp_files(path: Path) -> None:
    temp_dir = path.parent / ".tmp"
    if not temp_dir.exists():
        return
    for stale in temp_dir.glob(f".{path.name}.*.tmp"):
        try:
            stale.unlink()
        except OSError:
            pass
    try:
        temp_dir.rmdir()
    except OSError:
        pass


def backup_corrupt_config(path: Path) -> Path | None:
    if not path.exists():
        return None
    timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
    backup = path.with_name(f"config.corrupt.{timestamp}.json")
    try:
        path.replace(backup)
        return backup
    except OSError:
        return None


def _float_between(value: object, minimum: float, maximum: float, fallback: float) -> float:
    try:
        number = float(value)
    except (TypeError, ValueError):
        return fallback
    return max(minimum, min(maximum, number))


def _scene_for_kind(kind: str) -> str:
    mapping = {
        "cat": "cat_walk_top",
        "bubble": "bubble_drift",
        "seal": "seal_roll_bottom",
        "fish": "fish_swim",
        "star": "star_twinkle",
        "heart": "heart_float",
    }
    return mapping.get(kind, "cat_walk_top")


def _scene_path_for_bezier(path: BezierPath) -> ScenePath:
    return ScenePath(_nearest_path_point(path.start), _nearest_path_point(path.end))


def _nearest_path_point(point: PathPoint) -> str:
    candidates = {name: point_name_to_normalized(name) for name in PATH_POINTS}
    return min(candidates, key=lambda name: (point.x - candidates[name].x) ** 2 + (point.y - candidates[name].y) ** 2)
