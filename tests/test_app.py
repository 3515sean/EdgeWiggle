from __future__ import annotations

from pathlib import Path
import sys
import tempfile
import unittest
from unittest.mock import patch

from attention_overlay.app import app_root


class AppTests(unittest.TestCase):
    def test_app_root_uses_project_root_when_running_from_source(self) -> None:
        self.assertEqual(app_root(), Path(__file__).resolve().parent.parent)

    def test_app_root_uses_executable_directory_when_frozen(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            exe_path = Path(tmp) / "AttentionEdgeOverlay.exe"
            with patch.object(sys, "frozen", True, create=True), patch.object(sys, "executable", str(exe_path)):
                self.assertEqual(app_root(), Path(tmp).resolve())


if __name__ == "__main__":
    unittest.main()
