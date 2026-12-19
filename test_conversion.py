"""Run with python3 -m unittest test_conversion (Node.js needed for the CLI tests)."""
import shutil
import subprocess
import unittest
from pathlib import Path
from tempfile import TemporaryDirectory

from SRT_to_TXT import convert_srt_to_txt


class ConversionTests(unittest.TestCase):
    def setUp(self):
        folder = TemporaryDirectory()
        self.addCleanup(folder.cleanup)
        self.subtitle = Path(folder.name) / "Lesson 1.SRT"
        self.transcript = self.subtitle.with_suffix(".txt")
        self.subtitle.write_text("1\n00:00:01,500 --> 00:00:04,000\nHello, world.\n", encoding="utf-8")

    def test_python_preserves_files(self):
        convert_srt_to_txt(self.subtitle)
        self.assertEqual(self.transcript.read_text(encoding="utf-8"), "Hello, world.")
        self.transcript.write_text("Edited transcript", encoding="utf-8")
        with self.assertRaises(FileExistsError):
            convert_srt_to_txt(self.subtitle)
        with self.assertRaises(ValueError):
            convert_srt_to_txt(self.transcript)
        self.assertEqual(self.transcript.read_text(encoding="utf-8"), "Edited transcript")

    @unittest.skipUnless(shutil.which("node"), "Node.js required")
    def test_node_preserves_files(self):
        def convert(path):
            return subprocess.run(
                ["node", Path(__file__).with_name("convertToTXT.js"), path],
                capture_output=True, text=True, timeout=10,
            )

        self.assertEqual(convert(self.subtitle).returncode, 0)
        self.assertEqual(self.transcript.read_text(encoding="utf-8"), "Hello, world.")
        self.transcript.write_text("Edited transcript", encoding="utf-8")
        for path in (self.subtitle, self.transcript):
            result = convert(path)
            self.assertNotEqual(result.returncode, 0)
            self.assertNotIn("Converted", result.stdout)
            self.assertEqual(self.transcript.read_text(encoding="utf-8"), "Edited transcript")

        missing = self.subtitle.with_name("missing.srt")
        self.assertNotEqual(convert(missing).returncode, 0)
        self.assertFalse(missing.with_suffix(".txt").exists())
