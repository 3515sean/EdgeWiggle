# Attention Edge Overlay

A small Windows desktop overlay that places gentle, animated visual cues near
the screen edges. It is meant to pull attention into the periphery for a moment,
not to diagnose, treat, or cure any eye condition.

## Features

- Transparent, always-on-top, click-through overlay windows.
- One overlay per monitor.
- Three built-in scenes:
  - `cat_walk_top`: a small cat walks along the top edge.
  - `bubble_drift`: bubbles drift from lower-left to upper-right.
  - `seal_roll_bottom`: a seal rolls along the bottom edge.
- Multiple object types can be shown at the same time.
- Direction control for forward or reversed motion paths.
- System tray menu for pause/resume, scene selection, intensity, opacity, and
  quit.
- Startup control panel with a live preview.
- Local JSON settings in `config.json`.
- Fallback QPainter drawings, so missing `assets/` never blocks startup.

## Install

```powershell
python -m venv .venv
.\.venv\Scripts\Activate.ps1
pip install -r requirements.txt
```

## Run

```powershell
python main.py
```

The app opens a control panel on launch and also stays in the system tray.
Left-click the tray icon to reopen the control panel. Right-click it for quick
settings.

## Config

`config.json` is created next to `main.py` after settings change:

```json
{
  "enabled": true,
  "scene": "cat_walk_top",
  "scenes": ["cat_walk_top"],
  "direction": "forward",
  "intensity": "medium",
  "opacity": "medium",
  "monitor_mode": "all"
}
```

If the config is corrupt, the app backs it up as
`config.corrupt.YYYYMMDD_HHMMSS.json` and starts with safe defaults.

## Test

```powershell
python -m unittest
python -m compileall main.py attention_overlay tests
```

## Notes

This is intentionally not a medical product. If eye dryness, pain, vision
changes, or persistent discomfort are present, use this only as a comfort tool
and seek professional medical advice.
