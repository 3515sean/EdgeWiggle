from __future__ import annotations

from PySide6.QtCore import QElapsedTimer, QRect, Qt, QTimer
from PySide6.QtGui import QPainter
from PySide6.QtWidgets import QWidget

from .config import AppConfig
from .renderer import paint_drawable
from .scenes import multi_scene_drawables
from .win_flags import apply_click_through


FRAME_MS = 33


class OverlayWindow(QWidget):
    def __init__(self, screen_geometry: QRect, config: AppConfig) -> None:
        super().__init__()
        self._config = config
        self._elapsed = QElapsedTimer()
        self._elapsed.start()

        self.setWindowFlags(
            Qt.WindowType.FramelessWindowHint
            | Qt.WindowType.Tool
            | Qt.WindowType.WindowStaysOnTopHint
            | Qt.WindowType.WindowDoesNotAcceptFocus
        )
        self.setAttribute(Qt.WidgetAttribute.WA_TranslucentBackground, True)
        self.setAttribute(Qt.WidgetAttribute.WA_TransparentForMouseEvents, True)
        self.setAttribute(Qt.WidgetAttribute.WA_ShowWithoutActivating, True)
        self.setFocusPolicy(Qt.FocusPolicy.NoFocus)
        self.setGeometry(screen_geometry)

        self._timer = QTimer(self)
        self._timer.timeout.connect(self.update)
        self._timer.start(FRAME_MS)

    def showEvent(self, event) -> None:  # type: ignore[no-untyped-def]
        super().showEvent(event)
        apply_click_through(int(self.winId()))

    def update_config(self, config: AppConfig) -> None:
        self._config = config
        self.setVisible(config.enabled)
        if config.enabled and not self._timer.isActive():
            self._timer.start(FRAME_MS)
        elif not config.enabled and self._timer.isActive():
            self._timer.stop()
        self.update()

    def paintEvent(self, event) -> None:  # type: ignore[no-untyped-def]
        if not self._config.enabled:
            return

        painter = QPainter(self)
        painter.setRenderHint(QPainter.RenderHint.Antialiasing, True)
        painter.setRenderHint(QPainter.RenderHint.SmoothPixmapTransform, True)
        elapsed_s = self._elapsed.elapsed() / 1000.0
        drawables = multi_scene_drawables(
            self._config.scenes,
            elapsed_s,
            self.width(),
            self.height(),
            self._config.intensity,
            self._config.opacity,
            self._config.direction,
        )
        for drawable in drawables:
            paint_drawable(painter, drawable)
