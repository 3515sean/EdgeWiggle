from __future__ import annotations

from dataclasses import replace
import unittest

from attention_overlay.config import BezierPath, PathPoint, ScenePath, default_object_for_scene
from attention_overlay.scenes import bezier_position, drawables_for_object, multi_scene_drawables, opacity_value, scene_drawables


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
            {
                "cat_walk_top": ScenePath("top_left", "top_right"),
                "seal_roll_bottom": ScenePath("bottom_right", "bottom_left"),
            },
        )
        self.assertEqual({drawable.kind for drawable in drawables}, {"cat", "seal"})
        cat = next(drawable for drawable in drawables if drawable.kind == "cat")
        seal = next(drawable for drawable in drawables if drawable.kind == "seal")
        self.assertLess(cat.x, 960)
        self.assertGreater(seal.x, 960)

    def test_reverse_direction_changes_path(self) -> None:
        forward = scene_drawables(
            "seal_roll_bottom",
            1.25,
            1920,
            1080,
            "medium",
            "medium",
            ScenePath("bottom_left", "bottom_right"),
        )
        reverse = scene_drawables(
            "seal_roll_bottom",
            1.25,
            1920,
            1080,
            "medium",
            "medium",
            ScenePath("bottom_right", "bottom_left"),
        )
        self.assertNotEqual(forward[0].x, reverse[0].x)

    def test_bubble_vertical_left_path_moves_up_left_side(self) -> None:
        path = ScenePath("bottom_left", "top_left")
        early = scene_drawables("bubble_drift", 0.0, 1000, 800, "low", "medium", path)
        later = scene_drawables("bubble_drift", 1.0, 1000, 800, "low", "medium", path)
        self.assertLess(later[0].y, early[0].y)
        self.assertLess(early[0].x, 120)
        self.assertLess(later[0].x, 120)

    def test_bezier_path_positions_scale_with_screen(self) -> None:
        path = BezierPath(
            PathPoint(0.0, 0.0),
            PathPoint(0.0, 1.0),
            PathPoint(1.0, 0.0),
            PathPoint(1.0, 1.0),
        )
        small = bezier_position(path, 0.5, 500, 300, 20)
        large = bezier_position(path, 0.5, 1000, 600, 20)
        self.assertGreater(large[0], small[0])
        self.assertGreater(large[1], small[1])

    def test_object_asset_path_is_carried_to_drawable(self) -> None:
        obj = replace(default_object_for_scene("seal_roll_bottom"), asset_path="assets/seal.png")
        drawable = drawables_for_object(obj, 0.5, 1000, 800)[0]
        self.assertEqual(drawable.asset_path, "assets/seal.png")

    def test_opacity_fallback(self) -> None:
        self.assertEqual(opacity_value("unknown"), opacity_value("medium"))

    def test_zero_size_screen_returns_no_drawables(self) -> None:
        self.assertEqual(scene_drawables("cat_walk_top", 0, 0, 1080, "medium", "medium"), [])
        self.assertEqual(scene_drawables("cat_walk_top", 0, 1920, 0, "medium", "medium"), [])


if __name__ == "__main__":
    unittest.main()
