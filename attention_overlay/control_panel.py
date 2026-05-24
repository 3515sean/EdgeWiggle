from __future__ import annotations

from collections.abc import Callable
from dataclasses import replace
from pathlib import Path
import shutil

from PySide6.QtCore import QElapsedTimer, QPoint, QPointF, Qt, QTimer
from PySide6.QtGui import QColor, QCloseEvent, QMouseEvent, QPainter, QPainterPath, QPen
from PySide6.QtWidgets import (
    QApplication,
    QCheckBox,
    QComboBox,
    QFileDialog,
    QFrame,
    QGridLayout,
    QHBoxLayout,
    QLabel,
    QLineEdit,
    QPushButton,
    QScrollArea,
    QSizePolicy,
    QSlider,
    QVBoxLayout,
    QWidget,
)

from .config import AppConfig, BezierPath, MOTIONS, OverlayObject, PathPoint, clone_object, make_material_object
from .options import LEVEL_OPTIONS, MONITOR_OPTIONS, label_for
from .renderer import paint_drawable
from .scenes import config_drawables


ChangeCallback = Callable[..., None]
PathChangeCallback = Callable[[str, BezierPath], None]
SelectCallback = Callable[[str], None]

CONTROL_COLUMN_WIDTH = 360


class PreviewWidget(QWidget):
    def __init__(
        self,
        config: AppConfig,
        selected_id: str | None,
        on_path_change: PathChangeCallback,
        parent: QWidget | None = None,
    ) -> None:
        super().__init__(parent)
        self._config = config
        self._selected_id = selected_id
        self._on_path_change = on_path_change
        self._drag_handle: str | None = None
        self._elapsed = QElapsedTimer()
        self._elapsed.start()
        self.setMinimumSize(440, 300)
        self.setSizePolicy(QSizePolicy.Policy.Expanding, QSizePolicy.Policy.Expanding)
        self.setMouseTracking(True)

        self._timer = QTimer(self)
        self._timer.timeout.connect(self.update)
        self._timer.start(33)

    def set_config(self, config: AppConfig, selected_id: str | None) -> None:
        self._config = config
        self._selected_id = selected_id
        self.update()

    def paintEvent(self, event) -> None:  # type: ignore[no-untyped-def]
        painter = QPainter(self)
        painter.setRenderHint(QPainter.RenderHint.Antialiasing, True)
        painter.setRenderHint(QPainter.RenderHint.SmoothPixmapTransform, True)

        rect = self.rect().adjusted(1, 1, -1, -1)
        painter.setPen(QPen(QColor(202, 211, 222), 1))
        painter.setBrush(QColor(250, 252, 255))
        painter.drawRoundedRect(rect, 8, 8)

        painter.setPen(QPen(QColor(224, 229, 235), 1, Qt.PenStyle.DashLine))
        edge = 22
        painter.drawRect(rect.adjusted(edge, edge, -edge, -edge))

        elapsed_s = self._elapsed.elapsed() / 1000.0
        for drawable in config_drawables(self._config, elapsed_s, max(1, self.width()), max(1, self.height())):
            paint_drawable(painter, drawable)

        selected = self._selected_object()
        if selected:
            self._paint_path_editor(painter, selected.path)

    def mousePressEvent(self, event: QMouseEvent) -> None:
        if event.button() != Qt.MouseButton.LeftButton:
            return
        selected = self._selected_object()
        if not selected:
            return
        handle = self._nearest_handle(event.position(), selected.path)
        if handle:
            self._drag_handle = handle
            self.setCursor(Qt.CursorShape.ClosedHandCursor)

    def mouseMoveEvent(self, event: QMouseEvent) -> None:
        if not self._drag_handle:
            return
        selected = self._selected_object()
        if not selected:
            return
        point = self._screen_to_point(event.position())
        path = replace(selected.path, **{self._drag_handle: point})
        self._on_path_change(selected.id, path)

    def mouseReleaseEvent(self, event: QMouseEvent) -> None:
        self._drag_handle = None
        self.setCursor(Qt.CursorShape.ArrowCursor)

    def _selected_object(self) -> OverlayObject | None:
        for obj in self._config.objects:
            if obj.id == self._selected_id:
                return obj
        return None

    def _paint_path_editor(self, painter: QPainter, path: BezierPath) -> None:
        points = self._handle_points(path)
        curve = QPainterPath(points["start"])
        curve.cubicTo(points["control1"], points["control2"], points["end"])

        painter.save()
        painter.setPen(QPen(QColor(61, 127, 191), 2, Qt.PenStyle.SolidLine, Qt.PenCapStyle.RoundCap))
        painter.drawPath(curve)
        painter.setPen(QPen(QColor(98, 117, 140), 1, Qt.PenStyle.DashLine))
        painter.drawLine(points["start"], points["control1"])
        painter.drawLine(points["end"], points["control2"])

        colors = {
            "start": QColor(47, 133, 90),
            "control1": QColor(61, 127, 191),
            "control2": QColor(61, 127, 191),
            "end": QColor(188, 82, 82),
        }
        for name, point in points.items():
            painter.setPen(QPen(QColor(255, 255, 255), 2))
            painter.setBrush(colors[name])
            radius = 7 if name.startswith("control") else 8
            painter.drawEllipse(point, radius, radius)
        painter.restore()

    def _nearest_handle(self, position: QPointF, path: BezierPath) -> str | None:
        best_name = None
        best_distance = 14.0
        for name, point in self._handle_points(path).items():
            distance = ((position.x() - point.x()) ** 2 + (position.y() - point.y()) ** 2) ** 0.5
            if distance < best_distance:
                best_name = name
                best_distance = distance
        return best_name

    def _handle_points(self, path: BezierPath) -> dict[str, QPointF]:
        return {
            "start": self._point_to_screen(path.start),
            "control1": self._point_to_screen(path.control1),
            "control2": self._point_to_screen(path.control2),
            "end": self._point_to_screen(path.end),
        }

    def _edit_rect(self):
        return self.rect().adjusted(28, 28, -28, -28)

    def _point_to_screen(self, point: PathPoint) -> QPointF:
        rect = self._edit_rect()
        return QPointF(rect.left() + point.x * rect.width(), rect.top() + point.y * rect.height())

    def _screen_to_point(self, position: QPointF) -> PathPoint:
        rect = self._edit_rect()
        x = 0.0 if rect.width() <= 0 else (position.x() - rect.left()) / rect.width()
        y = 0.0 if rect.height() <= 0 else (position.y() - rect.top()) / rect.height()
        return PathPoint(max(0.0, min(1.0, x)), max(0.0, min(1.0, y)))


class ObjectCard(QFrame):
    def __init__(
        self,
        obj: OverlayObject,
        selected: bool,
        can_delete: bool,
        on_select: SelectCallback,
        on_update: Callable[[str], None],
        on_duplicate: Callable[[str], None],
        on_delete: Callable[[str], None],
        parent: QWidget | None = None,
    ) -> None:
        super().__init__(parent)
        self.obj = obj
        self._on_update = on_update
        self.setObjectName("objectCard")
        self.setProperty("selected", "true" if selected else "false")
        self.setSizePolicy(QSizePolicy.Policy.Expanding, QSizePolicy.Policy.Fixed)

        layout = QVBoxLayout(self)
        layout.setContentsMargins(10, 10, 10, 10)
        layout.setSpacing(8)

        top = QGridLayout()
        top.setContentsMargins(0, 0, 0, 0)
        self.enabled = QCheckBox()
        self.enabled.setChecked(obj.enabled)
        self.enabled.stateChanged.connect(lambda _state: on_update(obj.id))
        self.name_edit = QLineEdit(obj.name)
        self.name_edit.editingFinished.connect(lambda: on_update(obj.id))
        select_button = QPushButton("Select")
        select_button.clicked.connect(lambda _checked=False: on_select(obj.id))
        top.addWidget(self.enabled, 0, 0)
        top.addWidget(self.name_edit, 0, 1)
        top.addWidget(select_button, 0, 2)
        layout.addLayout(top)

        actions = QHBoxLayout()
        duplicate_button = QPushButton("Duplicate")
        duplicate_button.clicked.connect(lambda _checked=False: on_duplicate(obj.id))
        delete_button = QPushButton("Delete")
        delete_button.setEnabled(can_delete)
        delete_button.clicked.connect(lambda _checked=False: on_delete(obj.id))
        actions.addWidget(duplicate_button)
        actions.addWidget(delete_button)
        layout.addLayout(actions)

        self.motion_combo = QComboBox()
        for motion in MOTIONS:
            self.motion_combo.addItem(motion.title(), motion)
        self.motion_combo.setCurrentIndex(max(0, self.motion_combo.findData(obj.motion)))
        self.motion_combo.currentIndexChanged.connect(lambda _index: on_update(obj.id))
        layout.addWidget(self.motion_combo)

        self.size_slider = self._slider(obj.size, 12, 160, on_update)
        self.opacity_slider = self._slider(obj.opacity * 100.0, 5, 100, on_update)
        self.speed_slider = self._slider(obj.speed * 100.0, 5, 300, on_update)
        self.wobble_slider = self._slider(obj.wobble * 100.0, 0, 300, on_update)
        self.rotation_slider = self._slider(obj.rotation * 100.0, 0, 300, on_update)
        layout.addLayout(self._labeled("Size", self.size_slider))
        layout.addLayout(self._labeled("Opacity", self.opacity_slider))
        layout.addLayout(self._labeled("Speed", self.speed_slider))
        layout.addLayout(self._labeled("Wobble", self.wobble_slider))
        layout.addLayout(self._labeled("Rotation", self.rotation_slider))

    def values(self) -> dict[str, object]:
        return {
            "enabled": self.enabled.isChecked(),
            "name": self.name_edit.text().strip() or self.obj.name,
            "motion": self.motion_combo.currentData(),
            "size": float(self.size_slider.value()),
            "opacity": self.opacity_slider.value() / 100.0,
            "speed": self.speed_slider.value() / 100.0,
            "wobble": self.wobble_slider.value() / 100.0,
            "rotation": self.rotation_slider.value() / 100.0,
        }

    def _slider(self, value: float, minimum: int, maximum: int, on_update: Callable[[str], None]) -> QSlider:
        slider = QSlider(Qt.Orientation.Horizontal)
        slider.setRange(minimum, maximum)
        slider.setValue(int(round(value)))
        slider.valueChanged.connect(lambda _value: on_update(self.obj.id))
        return slider

    def _labeled(self, label: str, widget: QWidget) -> QHBoxLayout:
        layout = QHBoxLayout()
        layout.setContentsMargins(0, 0, 0, 0)
        text = QLabel(label)
        text.setMinimumWidth(58)
        layout.addWidget(text)
        layout.addWidget(widget, 1)
        return layout


class ControlPanelWindow(QWidget):
    def __init__(
        self,
        config: AppConfig,
        on_change: ChangeCallback,
        asset_dir: Path,
        parent: QWidget | None = None,
    ) -> None:
        super().__init__(parent)
        self._config = config
        self._on_change = on_change
        self._asset_dir = asset_dir
        self._selected_id = config.objects[0].id if config.objects else None
        self._syncing = False
        self._allow_close = False
        self._cards: dict[str, ObjectCard] = {}

        self.setWindowTitle("Attention Edge Overlay")
        self.resize(1040, 680)
        self.setMinimumSize(860, 560)

        root = QHBoxLayout(self)
        root.setContentsMargins(18, 18, 18, 18)
        root.setSpacing(18)

        controls = QFrame()
        controls.setObjectName("controls")
        controls.setMinimumWidth(CONTROL_COLUMN_WIDTH)
        controls.setMaximumWidth(590)
        controls_layout = QVBoxLayout(controls)
        controls_layout.setContentsMargins(0, 0, 0, 0)
        controls_layout.setSpacing(12)

        title = QLabel("Attention Edge Overlay")
        title.setObjectName("title")
        controls_layout.addWidget(title)

        self.status_label = QLabel()
        self.status_label.setObjectName("status")
        self.status_label.setWordWrap(True)
        controls_layout.addWidget(self.status_label)

        self.toggle_button = QPushButton()
        self.toggle_button.setObjectName("toggleButton")
        self.toggle_button.clicked.connect(lambda: self._emit_change(enabled=not self._config.enabled))
        controls_layout.addWidget(self.toggle_button)

        add_material = QPushButton("Add Material")
        add_material.clicked.connect(self._add_material)
        controls_layout.addWidget(add_material)

        controls_layout.addWidget(self._section_label("Objects"))
        self.objects_holder = QWidget()
        self.objects_layout = QVBoxLayout(self.objects_holder)
        self.objects_layout.setContentsMargins(0, 0, 0, 0)
        self.objects_layout.setSpacing(10)
        self.objects_layout.addStretch(1)
        controls_layout.addWidget(self.objects_holder)

        controls_layout.addWidget(self._section_label("Global"))
        self.intensity_combo = self._combo(LEVEL_OPTIONS, "intensity")
        self.opacity_combo = self._combo(LEVEL_OPTIONS, "opacity")
        self.monitor_combo = self._combo(MONITOR_OPTIONS, "monitor_mode")
        controls_layout.addLayout(self._labeled_combo("Intensity", self.intensity_combo))
        controls_layout.addLayout(self._labeled_combo("Opacity", self.opacity_combo))
        controls_layout.addLayout(self._labeled_combo("Monitor", self.monitor_combo))

        controls_scroll = QScrollArea()
        controls_scroll.setObjectName("controlsScroll")
        controls_scroll.setMinimumWidth(CONTROL_COLUMN_WIDTH)
        controls_scroll.setSizePolicy(QSizePolicy.Policy.Fixed, QSizePolicy.Policy.Expanding)
        controls_scroll.setWidgetResizable(True)
        controls_scroll.setFrameShape(QFrame.Shape.NoFrame)
        controls_scroll.setHorizontalScrollBarPolicy(Qt.ScrollBarPolicy.ScrollBarAlwaysOff)
        controls_scroll.setWidget(controls)

        preview_area = QFrame()
        preview_area.setObjectName("previewArea")
        preview_layout = QVBoxLayout(preview_area)
        preview_layout.setContentsMargins(0, 0, 0, 0)
        preview_layout.setSpacing(10)
        preview_header = QLabel("Live preview")
        preview_header.setObjectName("previewHeader")
        self.preview = PreviewWidget(config, self._selected_id, self._set_object_path)
        self.preview_caption = QLabel()
        self.preview_caption.setObjectName("previewCaption")
        self.preview_caption.setWordWrap(True)
        preview_layout.addWidget(preview_header)
        preview_layout.addWidget(self.preview, 1)
        preview_layout.addWidget(self.preview_caption)

        root.addWidget(controls_scroll)
        root.addWidget(preview_area, 1)

        self.setStyleSheet(STYLE)
        self.set_config(config)

    def show_and_raise(self) -> None:
        self.show()
        self._keep_on_screen()
        self.raise_()
        self.activateWindow()

    def _keep_on_screen(self) -> None:
        screen = QApplication.screenAt(self.frameGeometry().center()) or QApplication.primaryScreen()
        if not screen:
            return

        available = screen.availableGeometry()
        frame = self.frameGeometry()

        if frame.width() > available.width() or frame.height() > available.height():
            margins = self.contentsMargins()
            inner_width = max(
                self.minimumWidth(),
                available.width() - margins.left() - margins.right(),
            )
            inner_height = max(
                self.minimumHeight(),
                available.height() - margins.top() - margins.bottom(),
            )
            self.resize(inner_width, inner_height)
            frame = self.frameGeometry()

        if frame.width() >= available.width():
            next_x = available.left()
        else:
            next_x = min(max(frame.x(), available.left()), available.right() - frame.width() + 1)

        if frame.height() >= available.height():
            next_y = available.top()
        else:
            next_y = min(max(frame.y(), available.top()), available.bottom() - frame.height() + 1)

        if QPoint(next_x, next_y) != frame.topLeft():
            self.move(next_x, next_y)

    def set_config(self, config: AppConfig) -> None:
        self._config = config
        if self._selected_id not in {obj.id for obj in config.objects}:
            self._selected_id = config.objects[0].id if config.objects else None
        self.preview.set_config(config, self._selected_id)
        self._syncing = True
        try:
            self.toggle_button.setText("Pause overlay" if config.enabled else "Resume overlay")
            self.toggle_button.setProperty("enabledState", "on" if config.enabled else "off")
            self.toggle_button.style().unpolish(self.toggle_button)
            self.toggle_button.style().polish(self.toggle_button)
            self.status_label.setText("Overlay is running." if config.enabled else "Overlay is paused.")
            self.preview_caption.setText(
                f"{len(config.objects)} objects | "
                f"{label_for(LEVEL_OPTIONS, config.intensity)} intensity | "
                f"{label_for(LEVEL_OPTIONS, config.opacity)} opacity | "
                f"{label_for(MONITOR_OPTIONS, config.monitor_mode)}"
            )
            self._set_combo(self.intensity_combo, config.intensity)
            self._set_combo(self.opacity_combo, config.opacity)
            self._set_combo(self.monitor_combo, config.monitor_mode)
            current_ids = tuple(self._cards)
            next_ids = tuple(obj.id for obj in config.objects)
            if current_ids != next_ids:
                self._rebuild_object_cards()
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

    def _rebuild_object_cards(self) -> None:
        while self.objects_layout.count() > 1:
            item = self.objects_layout.takeAt(0)
            widget = item.widget()
            if widget:
                widget.deleteLater()
        self._cards = {}
        for obj in self._config.objects:
            card = ObjectCard(
                obj,
                obj.id == self._selected_id,
                len(self._config.objects) > 1,
                self._select_object,
                self._update_object_from_card,
                self._duplicate_object,
                self._delete_object,
            )
            self._cards[obj.id] = card
            self.objects_layout.insertWidget(self.objects_layout.count() - 1, card)

    def _emit_change(self, **changes: object) -> None:
        if self._syncing:
            return
        self._on_change(**changes)

    def _select_object(self, object_id: str) -> None:
        self._selected_id = object_id
        self.preview.set_config(self._config, self._selected_id)
        self._rebuild_object_cards()

    def _update_object_from_card(self, object_id: str) -> None:
        if self._syncing:
            return
        card = self._cards.get(object_id)
        if not card:
            return
        self._update_object(object_id, **card.values())

    def _set_object_path(self, object_id: str, path: BezierPath) -> None:
        self._update_object(object_id, path=path)

    def _update_object(self, object_id: str, **changes: object) -> None:
        objects = tuple(replace(obj, **changes) if obj.id == object_id else obj for obj in self._config.objects)
        self._emit_change(objects=objects)

    def _duplicate_object(self, object_id: str) -> None:
        objects = list(self._config.objects)
        for index, obj in enumerate(objects):
            if obj.id == object_id:
                cloned = clone_object(obj)
                objects.insert(index + 1, cloned)
                self._selected_id = cloned.id
                break
        self._emit_change(objects=tuple(objects))

    def _delete_object(self, object_id: str) -> None:
        if len(self._config.objects) <= 1:
            return
        objects = tuple(obj for obj in self._config.objects if obj.id != object_id)
        self._selected_id = objects[0].id if objects else None
        self._emit_change(objects=objects)

    def _add_material(self) -> None:
        file_name, _filter = QFileDialog.getOpenFileName(self, "Add Material", "", "PNG Images (*.png)")
        if not file_name:
            return
        source = Path(file_name)
        self._asset_dir.mkdir(parents=True, exist_ok=True)
        target = self._unique_asset_path(source.name)
        shutil.copy2(source, target)
        rel_path = target.relative_to(self._asset_dir.parent).as_posix()
        obj = make_material_object(rel_path, source.stem)
        self._selected_id = obj.id
        self._emit_change(objects=(*self._config.objects, obj))

    def _unique_asset_path(self, file_name: str) -> Path:
        stem = Path(file_name).stem or "material"
        suffix = ".png"
        candidate = self._asset_dir / f"{stem}{suffix}"
        index = 2
        while candidate.exists():
            candidate = self._asset_dir / f"{stem}-{index}{suffix}"
            index += 1
        return candidate

    def _combo(self, options: tuple[tuple[str, str], ...], field: str) -> QComboBox:
        combo = QComboBox()
        for value, label in options:
            combo.addItem(label, value)
        combo.currentIndexChanged.connect(lambda _index, field=field, combo=combo: self._emit_change(**{field: combo.currentData()}))
        return combo

    def _set_combo(self, combo: QComboBox, value: str) -> None:
        combo.setCurrentIndex(max(0, combo.findData(value)))

    def _section_label(self, text: str) -> QLabel:
        label = QLabel(text)
        label.setObjectName("sectionLabel")
        return label

    def _labeled_combo(self, label: str, combo: QComboBox) -> QHBoxLayout:
        layout = QHBoxLayout()
        text = QLabel(label)
        text.setMinimumWidth(58)
        layout.addWidget(text)
        layout.addWidget(combo, 1)
        return layout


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
QPushButton,
QLineEdit,
QComboBox {
  background: #ffffff;
  border: 1px solid #cfd7e2;
  border-radius: 7px;
  padding: 6px 8px;
}
QPushButton:hover {
  border-color: #3d7fbf;
}
QPushButton#toggleButton {
  background: #17324d;
  border-color: #17324d;
  color: white;
  font-size: 15px;
  font-weight: 700;
  min-height: 34px;
}
QPushButton#toggleButton[enabledState="off"] {
  background: #ffffff;
  border-color: #c45656;
  color: #9b2c2c;
}
QScrollArea#controlsScroll {
  background: transparent;
}
QFrame#objectCard {
  background: #ffffff;
  border: 1px solid #d5dde8;
  border-radius: 8px;
}
QFrame#objectCard[selected="true"] {
  border-color: #3d7fbf;
}
QSlider::groove:horizontal {
  height: 5px;
  background: #d8e0ea;
  border-radius: 3px;
}
QSlider::handle:horizontal {
  background: #3d7fbf;
  width: 14px;
  margin: -5px 0;
  border-radius: 7px;
}
"""
