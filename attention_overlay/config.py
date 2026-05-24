from __future__ import annotations

from dataclasses import dataclass, asdict
from datetime import datetime
import json
from pathlib import Path
from tempfile import NamedTemporaryFile
from typing import Any


SCENES = ("cat_walk_top", "bubble_drift", "seal_roll_bottom")
LEVELS = ("low", "medium", "high")
MONITOR_MODES = ("all", "primary")
DIRECTIONS = ("forward", "reverse")


@dataclass(frozen=True)
class AppConfig:
    enabled: bool = True
    scene: str = "cat_walk_top"
    scenes: tuple[str, ...] = ("cat_walk_top",)
    direction: str = "forward"
    intensity: str = "medium"
    opacity: str = "medium"
    monitor_mode: str = "all"

    def to_dict(self) -> dict[str, Any]:
        return asdict(self)


def normalize_config(raw: dict[str, Any] | None) -> AppConfig:
    raw = raw or {}
    scene = raw.get("scene", AppConfig.scene)
    if scene not in SCENES:
        scene = AppConfig.scene

    raw_scenes = raw.get("scenes")
    if isinstance(raw_scenes, list | tuple):
        scenes = tuple(item for item in raw_scenes if isinstance(item, str) and item in SCENES)
    else:
        scenes = ()
    if not scenes:
        scenes = (scene,)

    direction = raw.get("direction", AppConfig.direction)
    intensity = raw.get("intensity", AppConfig.intensity)
    opacity = raw.get("opacity", AppConfig.opacity)
    monitor_mode = raw.get("monitor_mode", AppConfig.monitor_mode)

    return AppConfig(
        enabled=bool(raw.get("enabled", AppConfig.enabled)),
        scene=scenes[0],
        scenes=scenes,
        direction=direction if direction in DIRECTIONS else AppConfig.direction,
        intensity=intensity if intensity in LEVELS else AppConfig.intensity,
        opacity=opacity if opacity in LEVELS else AppConfig.opacity,
        monitor_mode=monitor_mode if monitor_mode in MONITOR_MODES else AppConfig.monitor_mode,
    )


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
    content = json.dumps(config.to_dict(), indent=2, sort_keys=True) + "\n"
    with NamedTemporaryFile("w", encoding="utf-8", dir=path.parent, delete=False) as fh:
        fh.write(content)
        tmp_path = Path(fh.name)
    tmp_path.replace(path)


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
