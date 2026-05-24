from __future__ import annotations

from collections.abc import Callable

from PySide6.QtCore import QElapsedTimer, Qt, QTimer
from PySide6.QtGui import QColor, QCloseEvent, QPainter, QPen
from PySide6.QtWidgets import (
    QButtonGroup,
    QFrame,
    QGridLayout,
    QHBoxLayout,
    QLabel,
    QPushButton,
    QSizePolicy,
    QVBoxLayout,
    QWidget,
)

from .config import AppConfig
from .options import DIRECTION_OPTIONS, LEVEL_OPTIONS, MONITOR_OPTIONS, SCENE_OPTIONS, label_for
from .renderer import paint_drawable
from .scenes import multi_scene_drawables


ChangeCallback = Callable[..., None]


class PreviewWidget(QWidget):
    def __init__(self, config: AppConfig, parent: QWidget | None = None) -> None:
        super().__init__(parent)
        self._config = config
        self._elapsed = QElapsedTimer()
        self._elapsed.start()
        self.setMinimumSize(420, 260)
        self.setSizePolicy(QSizePolicy.Policy.Expanding, QSizePolicy.Policy.Expanding)

        self._timer = QTimer(self)
        self._timer.timeout.connect(self.update)
        self._timer.start(33)

    def set_config(self, config: AppConfig) -> None:
        self._config = config
        self.update()

    def paintEvent(self, event) -> None:  # type: ignore[no-untyped-def]
        painter = QPainter(self)
        painter.setRenderHint(QPainter.RenderHint.Antialiasing, True)
        painter.setRenderHint(QPainter.RenderHint.SmoothPixmapTransform, True)

        rect = self.rect().adjusted(1, 1, -1, -1)
        painter.setPen(QPen(QColor(210, 218, 226), 1))
        painter.setBrush(QColor(250, 252, 255))
        painter.drawRoundedRect(rect, 8, 8)

        painter.setPen(QPen(QColor(224, 229, 235), 1, Qt.PenStyle.DashLine))
        edge = 18
        painter.drawRect(rect.adjusted(edge, edge, -edge, -edge))

        elapsed_s = self._elapsed.elapsed() / 1000.0
        drawables = multi_scene_drawables(
            self._config.scenes,
            elapsed_s,
            max(1, self.width()),
            max(1, self.height()),
            self._config.intensity,
            self._config.opacity,
            self._config.direction,
        )
        for drawable in drawables:
            paint_drawable(painter, drawable)


class SceneCard(QPushButton):
    def __init__(self, value: str, title: str, subtitle: str, parent: QWidget | None = None) -> None:
        super().__init__(parent)
        self.value = value
        self.setCheckable(True)
        self.setCursor(Qt.CursorShape.PointingHandCursor)
        self.setText(f"{title}\n{subtitle}")
        self.setMinimumHeight(74)
        self.setSizePolicy(QSizePolicy.Policy.Expanding, QSizePolicy.Policy.Fixed)


class ControlPanelWindow(QWidget):
    def __init__(
        self,
        config: AppConfig,
        on_change: ChangeCallback,
        parent: QWidget | None = None,
    ) -> None:
        super().__init__(parent)
        self._config = config
        self._on_change = on_change
        self._syncing = False
        self._allow_close = False

        self.setWindowTitle("Attention Edge Overlay")
        self.resize(880, 580)
        self.setMinimumSize(760, 520)

        root = QHBoxLayout(self)
        root.setContentsMargins(18, 18, 18, 18)
        root.setSpacing(18)

        controls = QFrame()
        controls.setObjectName("controls")
        controls.setMinimumWidth(280)
        controls.setMaximumWidth(340)
        controls_layout = QVBoxLayout(controls)
        controls_layout.setContentsMargins(0, 0, 0, 0)
        controls_layout.setSpacing(14)

        title = QLabel("Attention Edge Overlay")
        title.setObjectName("title")
        controls_layout.addWidget(title)

        self.status_label = QLabel()
        self.status_label.setObjectName("status")
        self.status_label.setWordWrap(True)
        controls_layout.addWidget(self.status_label)

        self.toggle_button = QPushButton()
        self.toggle_button.setObjectName("toggleButton")
        self.toggle_button.setCursor(Qt.CursorShape.PointingHandCursor)
        self.toggle_button.setMinimumHeight(48)
        self.toggle_button.clicked.connect(lambda: self._emit_change(enabled=not self._config.enabled))
        controls_layout.addWidget(self.toggle_button)

        controls_layout.addWidget(self._section_label("Scene"))
        self.scene_group = QButtonGroup(self)
        self.scene_group.setExclusive(False)
        for value, title_text, subtitle in SCENE_OPTIONS:
            card = SceneCard(value, title_text, subtitle)
            card.clicked.connect(lambda _checked=False, value=value: self._toggle_scene(value))
            self.scene_group.addButton(card)
            controls_layout.addWidget(card)

        controls_layout.addWidget(self._section_label("Direction"))
        self.direction_group = self._segmented_buttons(DIRECTION_OPTIONS, "direction")
        controls_layout.addLayout(self.direction_group.layout)

        controls_layout.addWidget(self._section_label("Intensity"))
        self.intensity_group = self._segmented_buttons(LEVEL_OPTIONS, "intensity")
        controls_layout.addLayout(self.intensity_group.layout)

        controls_layout.addWidget(self._section_label("Opacity"))
        self.opacity_group = self._segmented_buttons(LEVEL_OPTIONS, "opacity")
        controls_layout.addLayout(self.opacity_group.layout)

        controls_layout.addWidget(self._section_label("Monitors"))
        self.monitor_group = self._segmented_buttons(MONITOR_OPTIONS, "monitor_mode")
        controls_layout.addLayout(self.monitor_group.layout)
        controls_layout.addStretch(1)

        preview_area = QFrame()
        preview_area.setObjectName("previewArea")
        preview_layout = QVBoxLayout(preview_area)
        preview_layout.setContentsMargins(0, 0, 0, 0)
        preview_layout.setSpacing(10)
        preview_header = QLabel("Live preview")
        preview_header.setObjectName("previewHeader")
        self.preview = PreviewWidget(config)
        self.preview_caption = QLabel()
        self.preview_caption.setObjectName("previewCaption")
        self.preview_caption.setWordWrap(True)
        preview_layout.addWidget(preview_header)
        preview_layout.addWidget(self.preview, 1)
        preview_layout.addWidget(self.preview_caption)

        root.addWidget(controls)
        root.addWidget(preview_area, 1)

        self.setStyleSheet(STYLE)
        self.set_config(config)

    def show_and_raise(self) -> None:
        self.show()
        self.raise_()
        self.activateWindow()

    def set_config(self, config: AppConfig) -> None:
        self._config = config
        self.preview.set_config(config)
        self._syncing = True
        try:
            self.toggle_button.setText("Pause overlay" if config.enabled else "Resume overlay")
            self.toggle_button.setProperty("enabledState", "on" if config.enabled else "off")
            self.toggle_button.style().unpolish(self.toggle_button)
            self.toggle_button.style().polish(self.toggle_button)
            self.status_label.setText("Overlay is running." if config.enabled else "Overlay is paused.")
            scene_names = ", ".join(label_for(SCENE_OPTIONS, scene) for scene in config.scenes)
            self.preview_caption.setText(
                f"{scene_names} | "
                f"{label_for(DIRECTION_OPTIONS, config.direction)} | "
                f"{label_for(LEVEL_OPTIONS, config.intensity)} intensity | "
                f"{label_for(LEVEL_OPTIONS, config.opacity)} opacity | "
                f"{label_for(MONITOR_OPTIONS, config.monitor_mode)}"
            )
            self._check_scene_values(config.scenes)
            self._check_group_value(self.direction_group.group, config.direction)
            self._check_group_value(self.intensity_group.group, config.intensity)
            self._check_group_value(self.opacity_group.group, config.opacity)
            self._check_group_value(self.monitor_group.group, config.monitor_mode)
        finally:
            self._syncing = False

    def closeEvent(self, event: QCloseEvent) -> None:
        if self._allow_close:
            event.accept()
            return
        event.ignore()
        self.hide()

    def allow_close(self) -> None:
        self._allow_close = True

    def _emit_change(self, **changes: object) -> None:
        if self._syncing:
            return
        self._on_change(**changes)

    def _toggle_scene(self, value: str) -> None:
        scenes = list(self._config.scenes)
        if value in scenes:
            if len(scenes) == 1:
                self._check_scene_values(tuple(scenes))
                return
            scenes.remove(value)
        else:
            scenes.append(value)
        self._emit_change(scene=scenes[0], scenes=tuple(scenes))

    def _section_label(self, text: str) -> QLabel:
        label = QLabel(text)
        label.setObjectName("sectionLabel")
        return label

    def _segmented_buttons(self, options: tuple[tuple[str, str], ...], field: str) -> "_SegmentedGroup":
        group = QButtonGroup(self)
        group.setExclusive(True)
        layout = QGridLayout()
        layout.setContentsMargins(0, 0, 0, 0)
        layout.setHorizontalSpacing(6)
        for index, (value, label) in enumerate(options):
            button = QPushButton(label)
            button.value = value  # type: ignore[attr-defined]
            button.setCheckable(True)
            button.setCursor(Qt.CursorShape.PointingHandCursor)
            button.setMinimumHeight(34)
            button.clicked.connect(lambda _checked=False, value=value, field=field: self._emit_change(**{field: value}))
            group.addButton(button)
            layout.addWidget(button, 0, index)
        return _SegmentedGroup(group, layout)

    def _check_scene_values(self, scenes: tuple[str, ...]) -> None:
        for button in self.scene_group.buttons():
            button.setChecked(getattr(button, "value", None) in scenes)

    def _check_group_value(self, group: QButtonGroup, value: str) -> None:
        for button in group.buttons():
            button_value = getattr(button, "value", None)
            button.setChecked(button_value == value)


class _SegmentedGroup:
    def __init__(self, group: QButtonGroup, layout: QGridLayout) -> None:
        self.group = group
        self.layout = layout


STYLE = """
QWidget {
  background: #f5f7fa;
  color: #1f2933;
  font-family: "Segoe UI", "Microsoft JhengHei UI", sans-serif;
  font-size: 13px;
}
QLabel#title {
  font-size: 22px;
  font-weight: 700;
}
QLabel#status,
QLabel#previewCaption {
  color: #5b6776;
}
QLabel#sectionLabel {
  color: #344052;
  font-weight: 700;
  margin-top: 4px;
}
QLabel#previewHeader {
  color: #1f2933;
  font-size: 18px;
  font-weight: 700;
}
QPushButton {
  background: #ffffff;
  border: 1px solid #cfd7e2;
  border-radius: 8px;
  padding: 7px 10px;
}
QPushButton:hover {
  border-color: #7ba6d9;
  background: #fafdff;
}
QPushButton:checked {
  background: #dff0ff;
  border-color: #3d7fbf;
  color: #123a5e;
  font-weight: 700;
}
QPushButton#toggleButton {
  background: #17324d;
  border-color: #17324d;
  color: white;
  font-size: 16px;
  font-weight: 700;
}
QPushButton#toggleButton[enabledState="off"] {
  background: #ffffff;
  border-color: #c45656;
  color: #9b2c2c;
}
"""
