# Attention Edge Overlay

A small Windows desktop overlay that places gentle, animated visual cues near
the screen edges.

## Features

- Transparent, always-on-top, click-through overlay windows.
- One overlay per monitor.
- Built-in fallback drawings:
  - `cat_walk_top`: a small cat walks along the top edge.
  - `bubble_drift`: bubbles drift along a configurable edge path.
  - `seal_roll_bottom`: a seal rolls along the bottom edge.
  - `fish_swim`: a fish swims along the bottom edge.
  - `star_twinkle`: a star twinkles along the top edge.
  - `heart_float`: a heart floats across the screen.
- Object instances can be duplicated, renamed, enabled, disabled, and deleted.
- Add PNG materials from the control panel. Files are copied into `assets/`.
- Drag Bezier path handles in the live preview to customize curved movement.
- Motion presets include float, shake, roll, sway, twinkle, and none, with
  sliders for size, opacity, speed, wobble, and rotation.
- System tray menu for pause/resume, object toggles, intensity, opacity, and
  quit.
- Startup control panel with a live preview.
- Local JSON settings in `config.json`.
- Fallback QPainter drawings, so missing `assets/` never blocks startup.

## Download

Download the latest Windows portable zip from the GitHub Releases page, unzip
it, and run `AttentionEdgeOverlay.exe`.

The portable build stores local settings next to the app as `config.json`.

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
