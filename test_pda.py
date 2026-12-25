import os
import tempfile
import unittest
import shutil
import subprocess
import time
from PySide6.QtGui import QImage, QPdfWriter, QPainter
from PySide6.QtCore import Qt, QUrl
from PySide6.QtMultimedia import QMediaPlayer
from pathlib import Path
from unittest.mock import patch

temp = tempfile.TemporaryDirectory()
os.environ.update(QT_QPA_PLATFORM="offscreen", XDG_CONFIG_HOME=temp.name,
                  XDG_DATA_HOME=temp.name)
from zemos import QApplication, PDA, games, THEMES

app = QApplication([])


class Tests(unittest.TestCase):
    def test_steam(self):
        home = Path(temp.name)
        main = home / ".steam/steam/steamapps"
        main.mkdir(parents=True)
        other = home / "Steam Library"
        (other / "steamapps").mkdir(parents=True)
        (main / "libraryfolders.vdf").write_text(f'"path" "{other}"')
        (other / "steamapps/appmanifest_42.acf").write_text('"appid" "42"\n"name" "Test"')
        self.assertEqual(games(home), {"42": "Test"})

    def test_window(self):
        w = PDA()
        w.show()
        for theme in THEMES:
            w.theme.setCurrentText(theme)
            for i in range(4):
                w.tabs.setCurrentIndex(i)
                app.processEvents()
                self.assertFalse(w.grab().isNull())
        w.url.setText("example.org")
        w.add_link()
        w.settings.sync()
        other = PDA()
        self.assertEqual(other.theme.currentText(), "Emisja")
        self.assertEqual(other.saved["example.org"], "https://example.org")
        other.links.setCurrentRow(1)
        other.remove_link()
        self.assertNotIn("example.org", other.saved)
        w.close()

    def fixture_pdf(self, path):
        writer = QPdfWriter(str(path))
        painter = QPainter(writer)
        painter.drawText(100, 100, "ZEMOS PDF")
        painter.end()
        del writer

    @patch("zemos.launch")
    def test_internal_text_image_pdf(self, launch):
        w = PDA()
        with tempfile.TemporaryDirectory() as root:
            directory = Path(root)
            text = directory / "plik ą.txt"
            text.write_text("ZEMOS: żółć", encoding="utf-8")
            w.go(directory)
            # Same path as the GUI file activation / address bar.
            w.path.setText(str(text))
            w.path.returnPressed.emit()
            self.assertEqual(w.tabs.currentIndex(), 1)
            self.assertIs(w.file_stack.currentWidget(), w.viewer)
            self.assertIs(w.viewer.stack.currentWidget(), w.viewer.text)
            self.assertEqual(w.viewer.text.toPlainText(), "ZEMOS: żółć")
            w.back_to_files()
            self.assertIs(w.file_stack.currentWidget(), w.navigator)
            self.assertEqual(w.current, directory)
            imgfile = directory / "obraz.png"
            img = QImage(16, 16, QImage.Format_RGB32)
            img.fill(0xff00ff00)
            self.assertTrue(img.save(str(imgfile)))
            w.go(imgfile)
            self.assertIs(w.viewer.stack.currentWidget(), w.viewer.image_scroll)
            self.assertFalse(w.viewer.image.pixmap().isNull())
            pdf = directory / "dokument.pdf"
            self.fixture_pdf(pdf)
            w.go(pdf)
            self.assertIs(w.viewer.stack.currentWidget(), w.viewer.pdf_page)
            self.assertEqual(w.viewer.pdf.pageCount(), 1)
            # Unsupported files must not be dispatched externally.
            unknown = directory / "dane.bin"
            unknown.write_bytes(b"\x00\xff\x00")
            w.go(unknown)
            self.assertEqual(w.viewer.kind, "unsupported")
            launch.assert_not_called()
        w.close()

    @unittest.skipUnless(shutil.which("ffmpeg"), "ffmpeg needed for media fixtures")
    @patch("zemos.launch")
    def test_media_loads_inside_pda(self, launch):
        w = PDA()
        with tempfile.TemporaryDirectory() as root:
            directory = Path(root)
            mp3 = directory / "cisza.mp3"
            mp4 = directory / "film.mp4"
            subprocess.run(["ffmpeg", "-v", "error", "-f", "lavfi", "-i", "anullsrc=r=44100:cl=mono",
                            "-t", "1", str(mp3)], check=True)
            subprocess.run(["ffmpeg", "-v", "error", "-f", "lavfi", "-i", "color=c=black:s=64x64:r=10",
                            "-t", "1", "-c:v", "mpeg4", str(mp4)], check=True)
            for path, kind in [(mp3, "audio"), (mp4, "video")]:
                w.go(path)
                self.assertEqual(w.viewer.kind, kind)
                self.assertIs(w.viewer.stack.currentWidget(), w.viewer.media_page)
                self.assertEqual(w.viewer.player.source(), QUrl.fromLocalFile(str(path)))
                limit = time.monotonic() + 5
                while w.viewer.player.duration() <= 0 and time.monotonic() < limit:
                    app.processEvents()
                    time.sleep(.02)
                self.assertGreater(w.viewer.player.duration(), 0, w.viewer.media_status.text())
                self.assertEqual(w.viewer.player.hasVideo(), kind == "video")
                w.back_to_files()
                self.assertTrue(w.viewer.player.source().isEmpty())
            launch.assert_not_called()
        w.close()

    @patch("zemos.launch")
    def test_odg_missing_renderer_stays_internal(self, launch):
        w = PDA()
        with tempfile.TemporaryDirectory() as root:
            file = Path(root) / "rysunek.odg"
            file.touch()
            with patch("viewer.shutil.which", return_value=None):
                w.go(file)
            self.assertEqual(w.viewer.kind, "odg")
            self.assertIn("libreoffice", w.viewer.message.text())
            launch.assert_not_called()
        w.close()

    @patch("zemos.launch")
    def test_odg_background_renderer_pdf(self, launch):
        # Exercise the actual process, temporary isolated profile, and PDF viewer;
        # use a deterministic fake converter where LibreOffice is not installed.
        w = PDA()
        with tempfile.TemporaryDirectory() as root:
            directory = Path(root)
            pdf = directory / "source.pdf"
            self.fixture_pdf(pdf)
            drawing = directory / "rysunek ą.odg"
            drawing.touch()
            converter = directory / "converter"
            converter.write_text("#!/usr/bin/env python3\n"
                                 "import sys, shutil, pathlib\n"
                                 "assert '--headless' in sys.argv and any(x.startswith('-env:UserInstallation=') for x in sys.argv)\n"
                                 "out=pathlib.Path(sys.argv[sys.argv.index('--outdir')+1])\n"
                                 f"shutil.copy({str(pdf)!r}, out / (pathlib.Path(sys.argv[-1]).stem + '.pdf'))\n")
            converter.chmod(0o755)
            with patch("viewer.shutil.which", return_value=str(converter)):
                w.go(drawing)
            limit = time.monotonic() + 5
            while w.viewer._job is not None and time.monotonic() < limit:
                app.processEvents()
                time.sleep(.02)
            self.assertIs(w.viewer.stack.currentWidget(), w.viewer.pdf_page)
            self.assertEqual(w.viewer.pdf.pageCount(), 1)
            w.back_to_files()
            self.assertIsNone(w.viewer._temp)
            launch.assert_not_called()
        w.close()

    @patch("zemos.QProcess.startDetached", return_value=(True, 123))
    @patch("zemos.programs", return_value=[("Discord", "/tmp/discord.desktop")])
    def test_program(self, programs, start):
        w = PDA()
        w.run_item(w.apps.item(0))
        start.assert_called_once_with("gio", ["launch", "/tmp/discord.desktop"])
