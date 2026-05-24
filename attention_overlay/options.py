from __future__ import annotations


SCENE_OPTIONS = (
    ("cat_walk_top", "Cat", "Walks along the top edge"),
    ("bubble_drift", "Bubbles", "Drifts from lower-left to upper-right"),
    ("seal_roll_bottom", "Seal", "Rolls along the bottom edge"),
    ("fish_swim", "Fish", "Swims along the bottom edge"),
    ("star_twinkle", "Star", "Twinkles along the top edge"),
    ("heart_float", "Heart", "Floats across the screen"),
)

LEVEL_OPTIONS = (
    ("low", "Low"),
    ("medium", "Medium"),
    ("high", "High"),
)

MONITOR_OPTIONS = (
    ("all", "All monitors"),
    ("primary", "Primary only"),
)

PATH_POINT_OPTIONS = (
    ("top_left", "Top left"),
    ("top_center", "Top center"),
    ("top_right", "Top right"),
    ("right_center", "Right center"),
    ("bottom_right", "Bottom right"),
    ("bottom_center", "Bottom center"),
    ("bottom_left", "Bottom left"),
    ("left_center", "Left center"),
)

PATH_PRESET_OPTIONS = (
    ("top_right", "top_left", "Top right -> Top left"),
    ("top_left", "top_right", "Top left -> Top right"),
    ("bottom_left", "bottom_right", "Bottom left -> Bottom right"),
    ("bottom_right", "bottom_left", "Bottom right -> Bottom left"),
    ("bottom_left", "top_left", "Bottom left -> Top left"),
    ("top_left", "bottom_left", "Top left -> Bottom left"),
    ("left_center", "right_center", "Left center -> Right center"),
    ("right_center", "left_center", "Right center -> Left center"),
)

def label_for(options: tuple[tuple[str, str], ...] | tuple[tuple[str, str, str], ...], value: str) -> str:
    for option in options:
        if option[0] == value:
            return option[1]
    return value
