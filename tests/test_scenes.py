from __future__ import annotations

import unittest

from attention_overlay.scenes import multi_scene_drawables, opacity_value, scene_drawables


class SceneTests(unittest.TestCase):
    def test_all_scenes_produce_drawables(self) -> None:
        for scene in ("cat_walk_top", "bubble_drift", "seal_roll_bottom"):
            with self.subTest(scene=scene):
                drawables = scene_drawables(scene, 1.25, 1920, 1080, "medium", "medium")
                self.assertGreaterEqual(len(drawables), 1)
                for drawable in drawables:
                    self.assertGreater(drawable.size, 0)
                    self.assertGreaterEqual(drawable.alpha, 0)
                    self.assertLessEqual(drawable.alpha, 1)

    def test_bubble_intensity_changes_count(self) -> None:
        low = scene_drawables("bubble_drift", 0.5, 1920, 1080, "low", "medium")
        high = scene_drawables("bubble_drift", 0.5, 1920, 1080, "high", "medium")
        self.assertLess(len(low), len(high))

    def test_multi_scene_drawables_combine_objects(self) -> None:
        drawables = multi_scene_drawables(
            ("cat_walk_top", "seal_roll_bottom"),
            1.25,
            1920,
            1080,
            "medium",
            "medium",
        )
        self.assertEqual({drawable.kind for drawable in drawables}, {"cat", "seal"})

    def test_reverse_direction_changes_path(self) -> None:
        forward = scene_drawables("seal_roll_bottom", 1.25, 1920, 1080, "medium", "medium", "forward")
        reverse = scene_drawables("seal_roll_bottom", 1.25, 1920, 1080, "medium", "medium", "reverse")
        self.assertNotEqual(forward[0].x, reverse[0].x)

    def test_opacity_fallback(self) -> None:
        self.assertEqual(opacity_value("unknown"), opacity_value("medium"))

    def test_zero_size_screen_returns_no_drawables(self) -> None:
        self.assertEqual(scene_drawables("cat_walk_top", 0, 0, 1080, "medium", "medium"), [])
        self.assertEqual(scene_drawables("cat_walk_top", 0, 1920, 0, "medium", "medium"), [])


if __name__ == "__main__":
    unittest.main()
