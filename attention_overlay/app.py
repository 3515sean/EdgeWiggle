from __future__ import annotations

from pathlib import Path
import sys

from PySide6.QtCore import QCoreApplication
from PySide6.QtGui import QAction, QIcon, QPainter, QPixmap, QColor
from PySide6.QtWidgets import QApplication, QMenu, QSystemTrayIcon

from .config import DIRECTIONS, LEVELS, SCENES, load_config, normalize_config, save_config
from .control_panel import ControlPanelWindow
from .options import DIRECTION_OPTIONS, LEVEL_OPTIONS, MONITOR_OPTIONS, SCENE_OPTIONS
from .overlay import OverlayWindow


APP_NAME = "Attention Edge Overlay"
CONFIG_PATH = Path(__file__).resolve().parent.parent / "config.json"


class OverlayApp:
    def __init__(self, qt_app: QApplication, config_path: Path = CONFIG_PATH) -> None:
        self.qt_app = qt_app
        self.config_path = config_path
        self.config = load_config(config_path)
        self.overlays: list[OverlayWindow] = []
        self.control_panel = ControlPanelWindow(self.config, self.set_config)
        self.tray = QSystemTrayIcon(self._make_icon(), qt_app)
        self.tray.setToolTip(APP_NAME)
        self.tray.activated.connect(self._on_tray_activated)

        self._rebuild_overlays()
        self._rebuild_menu()
        self.tray.show()
        self.control_panel.show_and_raise()

        self.qt_app.screenAdded.connect(lambda _screen: self._rebuild_overlays())
        self.qt_app.screenRemoved.connect(lambda _screen: self._rebuild_overlays())

    def _make_icon(self) -> QIcon:
        pixmap = QPixmap(64, 64)
        pixmap.fill(QColor(0, 0, 0, 0))
        painter = QPainter(pixmap)
        painter.setRenderHint(QPainter.RenderHint.Antialiasing, True)
        painter.setBrush(QColor(246, 175, 90))
        painter.setPen(QColor(96, 67, 50))
        painter.drawEllipse(10, 14, 44, 36)
        painter.setBrush(QColor(96, 67, 50))
        painter.drawEllipse(25, 29, 5, 5)
        painter.drawEllipse(37, 29, 5, 5)
        painter.end()
        return QIcon(pixmap)

    def _rebuild_overlays(self) -> None:
        for overlay in self.overlays:
            overlay.close()
            overlay.deleteLater()
        self.overlays.clear()

        screens = self.qt_app.screens()
        if self.config.monitor_mode == "primary" and self.qt_app.primaryScreen():
            screens = [self.qt_app.primaryScreen()]

        for screen in screens:
            overlay = OverlayWindow(screen.geometry(), self.config)
            self.overlays.append(overlay)
            if self.config.enabled:
                overlay.show()

    def _rebuild_menu(self) -> None:
        menu = QMenu()

        open_panel_action = QAction("Open Control Panel", menu)
        open_panel_action.triggered.connect(self.control_panel.show_and_raise)
        menu.addAction(open_panel_action)
        menu.addSeparator()

        enabled_action = QAction("Enabled", menu)
        enabled_action.setCheckable(True)
        enabled_action.setChecked(self.config.enabled)
        enabled_action.triggered.connect(lambda checked: self.set_config(enabled=checked))
        menu.addAction(enabled_action)

        scenes_menu = menu.addMenu("Objects")
        scene_labels = {value: title for value, title, _subtitle in SCENE_OPTIONS}
        for scene in SCENES:
            action = QAction(scene_labels[scene], scenes_menu)
            action.setCheckable(True)
            action.setChecked(scene in self.config.scenes)
            action.triggered.connect(lambda checked=False, scene=scene: self._set_scene_enabled(scene, checked))
            scenes_menu.addAction(action)

        direction_menu = menu.addMenu("Direction")
        direction_labels = {value: label for value, label in DIRECTION_OPTIONS}
        for direction in DIRECTIONS:
            action = QAction(direction_labels[direction], direction_menu)
            action.setCheckable(True)
            action.setChecked(self.config.direction == direction)
            action.triggered.connect(lambda _checked=False, direction=direction: self.set_config(direction=direction))
            direction_menu.addAction(action)

        intensity_menu = menu.addMenu("Intensity")
        level_labels = {value: label for value, label in LEVEL_OPTIONS}
        for level in LEVELS:
            action = QAction(level_labels[level], intensity_menu)
            action.setCheckable(True)
            action.setChecked(self.config.intensity == level)
            action.triggered.connect(lambda _checked=False, level=level: self.set_config(intensity=level))
            intensity_menu.addAction(action)

        opacity_menu = menu.addMenu("Opacity")
        for level in LEVELS:
            action = QAction(level_labels[level], opacity_menu)
            action.setCheckable(True)
            action.setChecked(self.config.opacity == level)
            action.triggered.connect(lambda _checked=False, level=level: self.set_config(opacity=level))
            opacity_menu.addAction(action)

        monitor_menu = menu.addMenu("Monitors")
        for mode, label in MONITOR_OPTIONS:
            action = QAction(label, monitor_menu)
            action.setCheckable(True)
            action.setChecked(self.config.monitor_mode == mode)
            action.triggered.connect(lambda _checked=False, mode=mode: self.set_config(monitor_mode=mode))
            monitor_menu.addAction(action)

        menu.addSeparator()
        quit_action = QAction("Quit", menu)
        quit_action.triggered.connect(self.quit)
        menu.addAction(quit_action)

        self.tray.setContextMenu(menu)

    def _on_tray_activated(self, reason: QSystemTrayIcon.ActivationReason) -> None:
        if reason == QSystemTrayIcon.ActivationReason.Trigger:
            self.control_panel.show_and_raise()

    def _set_scene_enabled(self, scene: str, enabled: bool) -> None:
        scenes = list(self.config.scenes)
        if enabled and scene not in scenes:
            scenes.append(scene)
        elif not enabled and scene in scenes:
            if len(scenes) == 1:
                self._rebuild_menu()
                return
            scenes.remove(scene)
        self.set_config(scene=scenes[0], scenes=tuple(scenes))

    def set_config(self, **changes: object) -> None:
        self.config = normalize_config({**self.config.to_dict(), **changes})
        save_config(self.config_path, self.config)
        if "monitor_mode" in changes:
            self._rebuild_overlays()
        else:
            for overlay in self.overlays:
                overlay.update_config(self.config)
        self.control_panel.set_config(self.config)
        self._rebuild_menu()

    def quit(self) -> None:
        self.control_panel.allow_close()
        self.tray.hide()
        for overlay in self.overlays:
            overlay.close()
        self.control_panel.close()
        QCoreApplication.quit()


def main() -> int:
    app = QApplication(sys.argv)
    app.setApplicationName(APP_NAME)
    app.setQuitOnLastWindowClosed(False)

    overlay_app = OverlayApp(app)
    app.aboutToQuit.connect(overlay_app.control_panel.allow_close)
    app.aboutToQuit.connect(lambda: overlay_app.tray.hide())
    return app.exec()
