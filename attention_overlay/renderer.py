from __future__ import annotations

import math

from PySide6.QtCore import QPointF, Qt
from PySide6.QtGui import QColor, QPainter, QPainterPath, QPen

from .scenes import Drawable


def paint_drawable(painter: QPainter, drawable: Drawable) -> None:
    painter.save()
    painter.setOpacity(max(0.0, min(1.0, drawable.alpha)))
    painter.translate(drawable.x, drawable.y)
    if drawable.rotation:
        painter.rotate(drawable.rotation)

    if drawable.kind == "bubble":
        paint_bubble(painter, drawable)
    elif drawable.kind == "seal":
        paint_seal(painter, drawable)
    else:
        paint_cat(painter, drawable)

    painter.restore()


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

