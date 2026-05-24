from __future__ import annotations

from pathlib import Path
import tempfile
import unittest

from attention_overlay.config import (
    AppConfig,
    BezierPath,
    PathPoint,
    clone_object,
    default_object_for_scene,
    load_config,
    make_material_object,
    normalize_config,
    save_config,
)


class ConfigTests(unittest.TestCase):
    def test_missing_config_uses_defaults(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "config.json"
            self.assertEqual(load_config(path), AppConfig())
            self.assertEqual(
                [obj.kind for obj in load_config(path).objects],
                ["cat", "bubble", "seal", "fish", "star", "heart"],
            )

    def test_invalid_values_are_normalized(self) -> None:
        config = normalize_config(
            {
                "enabled": False,
                "objects": [
                    {
                        "id": "one",
                        "name": "One",
                        "kind": "bad",
                        "motion": "bad",
                        "size": 999,
                        "opacity": 2,
                        "speed": -1,
                        "path": {"start": {"x": -1, "y": 2}},
                    }
                ],
                "intensity": "loud",
                "opacity": "medium",
                "monitor_mode": "all",
            }
        )
        obj = config.objects[0]
        self.assertFalse(config.enabled)
        self.assertEqual(obj.kind, "image")
        self.assertEqual(obj.motion, "float")
        self.assertEqual(obj.size, 240.0)
        self.assertEqual(obj.opacity, 1.0)
        self.assertEqual(obj.speed, 0.05)
        self.assertEqual(obj.path.start, PathPoint(0.0, 1.0))
        self.assertEqual(config.intensity, "medium")
        self.assertEqual(config.opacity, "medium")
        self.assertEqual(config.monitor_mode, "all")

    def test_save_then_load_round_trip(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "config.json"
            expected = AppConfig(
                enabled=False,
                objects=(default_object_for_scene("bubble_drift"), make_material_object("assets/moon.png", "Moon")),
                intensity="high",
                opacity="low",
                monitor_mode="primary",
            )
            save_config(path, expected)
            self.assertEqual(load_config(path), expected)

    def test_save_config_does_not_leave_root_temp_files(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            path = root / "config.json"
            save_config(path, AppConfig())
            save_config(path, AppConfig(enabled=False))
            root_temp_files = [item for item in root.iterdir() if item.is_file() and item.name.startswith("tmp")]
            self.assertEqual(root_temp_files, [])
            self.assertEqual(list((root / ".tmp").glob("*")), [])

    def test_legacy_scenes_migrate_to_objects_and_preserve_duplicates(self) -> None:
        config = normalize_config(
            {
                "scenes": ["bubble_drift", "bubble_drift", "seal_roll_bottom"],
                "scene_paths": {"bubble_drift": {"start": "bottom_left", "end": "top_left"}},
            }
        )
        self.assertEqual([obj.kind for obj in config.objects], ["bubble", "bubble", "seal"])
        self.assertNotEqual(config.objects[0].id, config.objects[1].id)
        self.assertEqual(config.objects[0].path.start, PathPoint(0.0, 1.0))
        self.assertEqual(config.objects[0].path.end, PathPoint(0.0, 0.0))

    def test_legacy_reverse_direction_reverses_default_paths(self) -> None:
        config = normalize_config({"scene": "cat_walk_top", "direction": "reverse"})
        self.assertEqual(config.objects[0].path.start, PathPoint(0.0, 0.0))
        self.assertEqual(config.objects[0].path.end, PathPoint(1.0, 0.0))

    def test_object_clone_has_independent_id(self) -> None:
        original = default_object_for_scene("bubble_drift")
        cloned = clone_object(original)
        self.assertNotEqual(original.id, cloned.id)
        self.assertEqual(original.kind, cloned.kind)
        self.assertEqual(original.path, cloned.path)

    def test_object_path_is_normalized(self) -> None:
        path = BezierPath(PathPoint(-1, 0), PathPoint(0.25, 0.25), PathPoint(0.75, 0.75), PathPoint(2, 1))
        config = normalize_config({"objects": [{"id": "x", "kind": "image", "path": path}]})
        self.assertEqual(config.objects[0].path.start, PathPoint(0.0, 0.0))
        self.assertEqual(config.objects[0].path.end, PathPoint(1.0, 1.0))

    def test_corrupt_config_is_backed_up(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "config.json"
            path.write_text("{not json", encoding="utf-8")
            self.assertEqual(load_config(path), AppConfig())
            self.assertFalse(path.exists())
            backups = list(Path(tmp).glob("config.corrupt.*.json"))
            self.assertEqual(len(backups), 1)


if __name__ == "__main__":
    unittest.main()
