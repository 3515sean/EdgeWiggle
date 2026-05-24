from __future__ import annotations

import math
from pathlib import Path

from PySide6.QtCore import QPointF, QRectF, Qt
from PySide6.QtGui import QColor, QPainter, QPainterPath, QPen, QPixmap

from .scenes import Drawable


PROJECT_ROOT = Path(__file__).resolve().parent.parent
_PIXMAP_CACHE: dict[str, QPixmap | None] = {}


def paint_drawable(painter: QPainter, drawable: Drawable) -> None:
    painter.save()
    painter.setOpacity(max(0.0, min(1.0, drawable.alpha)))
    painter.translate(drawable.x, drawable.y)
    if drawable.rotation:
        painter.rotate(drawable.rotation)

    if drawable.asset_path and paint_asset(painter, drawable):
        painter.restore()
        return

    if drawable.kind == "bubble":
        paint_bubble(painter, drawable)
    elif drawable.kind == "seal":
        paint_seal(painter, drawable)
    elif drawable.kind == "fish":
        paint_fish(painter, drawable)
    elif drawable.kind == "star":
        paint_star(painter, drawable)
    elif drawable.kind == "heart":
        paint_heart(painter, drawable)
    elif drawable.kind == "image":
        paint_image_placeholder(painter, drawable)
    else:
        paint_cat(painter, drawable)

    painter.restore()


def paint_asset(painter: QPainter, drawable: Drawable) -> bool:
    pixmap = load_asset_pixmap(drawable.asset_path)
    if pixmap is None or pixmap.isNull():
        return False
    width = pixmap.width()
    height = pixmap.height()
    if width <= 0 or height <= 0:
        return False
    if width >= height:
        target_w = drawable.size
        target_h = drawable.size * height / width
    else:
        target_h = drawable.size
        target_w = drawable.size * width / height
    painter.drawPixmap(QRectF(-target_w / 2.0, -target_h / 2.0, target_w, target_h), pixmap, QRectF(pixmap.rect()))
    return True


def load_asset_pixmap(asset_path: str | None) -> QPixmap | None:
    if not asset_path:
        return None
    if asset_path in _PIXMAP_CACHE:
        return _PIXMAP_CACHE[asset_path]
    path = Path(asset_path)
    if not path.is_absolute():
        path = PROJECT_ROOT / path
    pixmap = QPixmap(str(path))
    _PIXMAP_CACHE[asset_path] = None if pixmap.isNull() else pixmap
    return _PIXMAP_CACHE[asset_path]


def paint_bubble(painter: QPainter, drawable: Drawable) -> None:
    size = drawable.size
    bubble = QColor(109, 213, 237, 120)
    shine = QColor(255, 255, 255, 165)
    painter.setPen(QPen(QColor(255, 255, 255, 145), max(1.0, size * 0.055)))
    painter.setBrush(bubble)
    painter.drawEllipse(QPointF(0.0, 0.0), size * 0.5, size * 0.5)
    painter.setPen(Qt.PenStyle.NoPen)
    painter.setBrush(shine)
    painter.drawEllipse(QPointF(-size * 0.16, -size * 0.18), size * 0.12, size * 0.08)


def paint_image_placeholder(painter: QPainter, drawable: Drawable) -> None:
    size = drawable.size
    painter.setPen(QPen(QColor(93, 110, 130), max(1.0, size * 0.04)))
    painter.setBrush(QColor(230, 236, 244, 180))
    painter.drawRoundedRect(-size * 0.42, -size * 0.34, size * 0.84, size * 0.68, size * 0.08, size * 0.08)
    painter.setPen(Qt.PenStyle.NoPen)
    painter.setBrush(QColor(93, 110, 130, 150))
    painter.drawEllipse(QPointF(-size * 0.18, -size * 0.1), size * 0.08, size * 0.08)
    path = QPainterPath()
    path.moveTo(-size * 0.34, size * 0.22)
    path.lineTo(-size * 0.08, -size * 0.04)
    path.lineTo(size * 0.08, size * 0.12)
    path.lineTo(size * 0.2, 0.0)
    path.lineTo(size * 0.34, size * 0.22)
    path.closeSubpath()
    painter.drawPath(path)


def paint_cat(painter: QPainter, drawable: Drawable) -> None:
    size = drawable.size
    body = QColor(246, 175, 90)
    dark = QColor(96, 67, 50)
    pink = QColor(255, 167, 178)
    leg_offset = abs(math.sin(drawable.phase)) * size * 0.08

    painter.setPen(Qt.PenStyle.NoPen)
    painter.setBrush(body)
    painter.drawRoundedRect(-size * 0.42, -size * 0.12, size * 0.68, size * 0.34, size * 0.14, size * 0.14)
    painter.drawEllipse(QPointF(size * 0.26, -size * 0.13), size * 0.2, size * 0.19)

    left_ear = QPainterPath()
    left_ear.moveTo(size * 0.12, -size * 0.24)
    left_ear.lineTo(size * 0.2, -size * 0.43)
    left_ear.lineTo(size * 0.31, -size * 0.24)
    left_ear.closeSubpath()
    right_ear = QPainterPath()
    right_ear.moveTo(size * 0.27, -size * 0.24)
    right_ear.lineTo(size * 0.39, -size * 0.39)
    right_ear.lineTo(size * 0.43, -size * 0.18)
    right_ear.closeSubpath()
    painter.drawPath(left_ear)
    painter.drawPath(right_ear)

    painter.setBrush(pink)
    painter.drawEllipse(QPointF(size * 0.35, -size * 0.06), size * 0.035, size * 0.028)

    painter.setBrush(dark)
    painter.drawEllipse(QPointF(size * 0.21, -size * 0.16), size * 0.025, size * 0.025)
    painter.drawEllipse(QPointF(size * 0.33, -size * 0.16), size * 0.025, size * 0.025)
    painter.setPen(QPen(dark, max(2.0, size * 0.045), Qt.PenStyle.SolidLine, Qt.PenCapStyle.RoundCap))
    painter.drawArc(-size * 0.62, -size * 0.28, size * 0.34, size * 0.38, 10 * 16, 180 * 16)
    painter.drawLine(-size * 0.28, size * 0.18, -size * 0.28, size * 0.32 + leg_offset)
    painter.drawLine(-size * 0.05, size * 0.18, -size * 0.05, size * 0.32 - leg_offset)
    painter.drawLine(size * 0.13, size * 0.18, size * 0.13, size * 0.3 + leg_offset)


def paint_seal(painter: QPainter, drawable: Drawable) -> None:
    size = drawable.size
    body = QColor(178, 199, 214)
    belly = QColor(230, 238, 243)
    dark = QColor(55, 70, 78)

    painter.setPen(Qt.PenStyle.NoPen)
    painter.setBrush(body)
    painter.drawEllipse(QPointF(0.0, 0.0), size * 0.52, size * 0.34)
    painter.drawEllipse(QPointF(size * 0.34, -size * 0.1), size * 0.22, size * 0.2)
    painter.setBrush(belly)
    painter.drawEllipse(QPointF(-size * 0.06, size * 0.03), size * 0.3, size * 0.18)
    painter.setBrush(dark)
    painter.drawEllipse(QPointF(size * 0.31, -size * 0.15), size * 0.025, size * 0.025)
    painter.drawEllipse(QPointF(size * 0.42, -size * 0.15), size * 0.025, size * 0.025)
    painter.drawEllipse(QPointF(size * 0.38, -size * 0.08), size * 0.035, size * 0.025)
    painter.setPen(QPen(dark, max(1.0, size * 0.025), Qt.PenStyle.SolidLine, Qt.PenCapStyle.RoundCap))
    painter.drawLine(size * 0.37, -size * 0.05, size * 0.24, -size * 0.02)
    painter.drawLine(size * 0.39, -size * 0.05, size * 0.52, -size * 0.02)



def paint_fish(painter: QPainter, drawable: Drawable) -> None:
    size = drawable.size
    body = QColor(86, 160, 210)
    belly = QColor(200, 230, 250)
    dark = QColor(40, 70, 100)
    tail_sway = math.sin(drawable.phase) * size * 0.15

    painter.setPen(Qt.PenStyle.NoPen)
    painter.setBrush(body)
    painter.drawEllipse(QPointF(0.0, 0.0), size * 0.4, size * 0.22)

    tail = QPainterPath()
    tail.moveTo(size * 0.35, 0.0)
    tail.lineTo(size * 0.55, -size * 0.18 + tail_sway)
    tail.lineTo(size * 0.55, size * 0.18 + tail_sway)
    tail.closeSubpath()
    painter.drawPath(tail)

    dorsal = QPainterPath()
    dorsal.moveTo(-size * 0.1, -size * 0.18)
    dorsal.lineTo(size * 0.1, -size * 0.35)
    dorsal.lineTo(size * 0.25, -size * 0.18)
    dorsal.closeSubpath()
    painter.drawPath(dorsal)

    painter.setBrush(belly)
    painter.drawEllipse(QPointF(-size * 0.05, size * 0.08), size * 0.22, size * 0.1)

    painter.setBrush(dark)
    painter.drawEllipse(QPointF(size * 0.22, -size * 0.06), size * 0.04, size * 0.04)
    painter.setBrush(QColor(255, 255, 255))
    painter.drawEllipse(QPointF(size * 0.23, -size * 0.07), size * 0.015, size * 0.015)


def paint_star(painter: QPainter, drawable: Drawable) -> None:
    size = drawable.size
    star_color = QColor(255, 215, 80, 220)
    shine = QColor(255, 245, 180, 180)

    painter.setPen(Qt.PenStyle.NoPen)
    painter.setBrush(star_color)
    path = QPainterPath()
    outer_r = size * 0.5
    inner_r = size * 0.2
    for i in range(10):
        angle = math.pi / 2.0 + i * math.pi / 5.0
        r = outer_r if i % 2 == 0 else inner_r
        x = math.cos(angle) * r
        y = -math.sin(angle) * r
        if i == 0:
            path.moveTo(x, y)
        else:
            path.lineTo(x, y)
    path.closeSubpath()
    painter.drawPath(path)

    painter.setBrush(shine)
    painter.drawEllipse(QPointF(0.0, 0.0), size * 0.1, size * 0.1)


def paint_heart(painter: QPainter, drawable: Drawable) -> None:
    size = drawable.size
    heart_color = QColor(255, 120, 150, 220)
    highlight = QColor(255, 200, 210, 160)
    s = size * 0.5

    painter.setPen(Qt.PenStyle.NoPen)
    painter.setBrush(heart_color)
    path = QPainterPath()
    path.moveTo(0.0, s * 0.3)
    path.cubicTo(-s * 0.5, -s * 0.2, -s * 0.5, -s * 0.5, 0.0, -s * 0.15)
    path.cubicTo(s * 0.5, -s * 0.5, s * 0.5, -s * 0.2, 0.0, s * 0.3)
    path.closeSubpath()
    painter.drawPath(path)

    painter.setBrush(highlight)
    painter.drawEllipse(QPointF(-size * 0.12, -size * 0.12), size * 0.08, size * 0.06)
