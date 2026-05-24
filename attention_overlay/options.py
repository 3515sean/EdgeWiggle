from __future__ import annotations


SCENE_OPTIONS = (
    ("cat_walk_top", "Cat", "Walks along the top edge"),
    ("bubble_drift", "Bubbles", "Drifts from lower-left to upper-right"),
    ("seal_roll_bottom", "Seal", "Rolls along the bottom edge"),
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

DIRECTION_OPTIONS = (
    ("forward", "Forward"),
    ("reverse", "Reverse"),
)


def label_for(options: tuple[tuple[str, str], ...] | tuple[tuple[str, str, str], ...], value: str) -> str:
    for option in options:
        if option[0] == value:
            return option[1]
    return value
