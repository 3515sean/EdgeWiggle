from __future__ import annotations

from pathlib import Path
import tempfile
import unittest

from attention_overlay.config import AppConfig, load_config, normalize_config, save_config


class ConfigTests(unittest.TestCase):
    def test_missing_config_uses_defaults(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "config.json"
            self.assertEqual(load_config(path), AppConfig())

    def test_invalid_values_are_normalized(self) -> None:
        config = normalize_config(
            {
                "enabled": False,
                "scene": "unknown",
                "scenes": ["cat_walk_top", "bad", "seal_roll_bottom"],
                "direction": "sideways",
                "intensity": "loud",
                "opacity": "medium",
                "monitor_mode": "all",
            }
        )
        self.assertFalse(config.enabled)
        self.assertEqual(config.scene, "cat_walk_top")
        self.assertEqual(config.scenes, ("cat_walk_top", "seal_roll_bottom"))
        self.assertEqual(config.direction, "forward")
        self.assertEqual(config.intensity, "medium")
        self.assertEqual(config.opacity, "medium")
        self.assertEqual(config.monitor_mode, "all")

    def test_save_then_load_round_trip(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "config.json"
            expected = AppConfig(
                enabled=False,
                scene="bubble_drift",
                scenes=("bubble_drift", "seal_roll_bottom"),
                direction="reverse",
                intensity="high",
                opacity="low",
                monitor_mode="primary",
            )
            save_config(path, expected)
            self.assertEqual(load_config(path), expected)

    def test_legacy_scene_becomes_single_active_scene(self) -> None:
        config = normalize_config({"scene": "seal_roll_bottom"})
        self.assertEqual(config.scene, "seal_roll_bottom")
        self.assertEqual(config.scenes, ("seal_roll_bottom",))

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
