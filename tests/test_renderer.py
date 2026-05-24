from __future__ import annotations

from pathlib import Path
import tempfile
import unittest

from attention_overlay.scenes import Drawable

try:
    from PySide6.QtGui import QColor, QImage, QPainter
    from PySide6.QtWidgets import QApplication

    from attention_overlay.renderer import paint_asset
except ModuleNotFoundError:  # pragma: no cover - depends on local GUI dependencies.
    QColor = QImage = QPainter = QApplication = None  # type: ignore[assignment]
    paint_asset = None  # type: ignore[assignment]


class RendererTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls) -> None:
        if QApplication is None:
            raise unittest.SkipTest("PySide6 is not installed")
        cls.app = QApplication.instance() or QApplication([])

    def test_missing_asset_falls_back(self) -> None:
        image = QImage(32, 32, QImage.Format.Format_ARGB32)
        image.fill(QColor(0, 0, 0, 0))
        painter = QPainter(image)
        try:
            self.assertFalse(paint_asset(painter, Drawable("image", 16, 16, 24, 1, asset_path="missing.png")))
        finally:
            painter.end()

    def test_png_asset_can_be_painted(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "asset.png"
            asset = QImage(8, 8, QImage.Format.Format_ARGB32)
            asset.fill(QColor(255, 0, 0, 255))
            self.assertTrue(asset.save(str(path)))

            image = QImage(32, 32, QImage.Format.Format_ARGB32)
            image.fill(QColor(0, 0, 0, 0))
            painter = QPainter(image)
            try:
                self.assertTrue(paint_asset(painter, Drawable("image", 16, 16, 24, 1, asset_path=str(path))))
            finally:
                painter.end()


if __name__ == "__main__":
    unittest.main()
