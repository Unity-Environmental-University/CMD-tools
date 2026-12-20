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

    def check_numeric_captions(self, convert):
        lines = [
            "\ufeff1", "00:00:00,000 --> 00:00:01,000", "2026", "",
            " 2 ", "00:00:01.000 --> 00:00:02.000", "Total", "42", "-3.5", "",
            "3", "00:00:02,000 --> 00:00:04,000", "Two", "words", "3", "",
            "00:00:04,000 --> 00:00:05,000", "004",
        ]
        for i, newline in enumerate(("\n", "\r\n", "\r")):
            with self.subTest(newline=newline):
                source = self.subtitle.with_name(f"Numbers {i}.srt")
                original = newline.join(lines).encode("utf-8")
                source.write_bytes(original)
                convert(source)
                self.assertEqual(source.read_bytes(), original)
                self.assertEqual(
                    source.with_suffix(".txt").read_text(encoding="utf-8"),
                    "2026\nTotal\n42\n-3.5\nTwo words\n3\n004",
                )

    def test_python_preserves_numeric_captions(self):
        self.check_numeric_captions(convert_srt_to_txt)

    @unittest.skipUnless(shutil.which("node"), "Node.js required")
    def test_node_preserves_numeric_captions(self):
        def convert(path):
            subprocess.run(
                ["node", Path(__file__).with_name("convertToTXT.js"), path],
                capture_output=True, text=True, check=True, timeout=10,
            )

        self.check_numeric_captions(convert)

    @unittest.skipUnless(shutil.which("node"), "Node.js required")
    def test_only_one_converter_can_create_the_transcript(self):
        original = self.subtitle.read_bytes()
        with subprocess.Popen(
            ["node", Path(__file__).with_name("convertToTXT.js"), self.subtitle],
            stdout=subprocess.PIPE, stderr=subprocess.PIPE, text=True,
        ) as node:
            try:
                convert_srt_to_txt(self.subtitle)
                python_wrote = True
            except FileExistsError:
                python_wrote = False
            _, error = node.communicate(timeout=10)
            self.assertEqual(node.returncode, 1 if python_wrote else 0, error)
            if python_wrote:
                self.assertIn("Move or rename", error)
        self.assertEqual(self.transcript.read_text(encoding="utf-8"), "Hello, world.")
        self.assertEqual(self.subtitle.read_bytes(), original)
