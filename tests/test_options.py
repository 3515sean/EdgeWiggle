from __future__ import annotations

import unittest

from attention_overlay.options import LEVEL_OPTIONS, MONITOR_OPTIONS, PATH_POINT_OPTIONS, SCENE_OPTIONS, label_for


class OptionsTests(unittest.TestCase):
    def test_label_for_scene_options(self) -> None:
        self.assertEqual(label_for(SCENE_OPTIONS, "cat_walk_top"), "Cat")
        self.assertEqual(label_for(SCENE_OPTIONS, "bubble_drift"), "Bubbles")

    def test_label_for_level_options(self) -> None:
        self.assertEqual(label_for(LEVEL_OPTIONS, "medium"), "Medium")

    def test_label_for_monitor_options(self) -> None:
        self.assertEqual(label_for(MONITOR_OPTIONS, "primary"), "Primary only")

    def test_label_for_path_point_options(self) -> None:
        self.assertEqual(label_for(PATH_POINT_OPTIONS, "bottom_left"), "Bottom left")

    def test_label_for_unknown_value_falls_back_to_value(self) -> None:
        self.assertEqual(label_for(LEVEL_OPTIONS, "custom"), "custom")


if __name__ == "__main__":
    unittest.main()
