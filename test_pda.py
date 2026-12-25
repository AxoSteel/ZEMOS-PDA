import os
import tempfile
import unittest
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

    @patch("zemos.launch")
    def test_files(self, launch):
        w = PDA()
        for ext in ("txt", "mp3", "mp4", "pdf", "odg"):
            path = Path(temp.name) / ("plik ą." + ext)
            path.touch()
            w.go(path)
            self.assertEqual(launch.call_args.args[0].toLocalFile(), str(path))

    @patch("zemos.QProcess.startDetached", return_value=(True, 123))
    @patch("zemos.programs", return_value=[("Discord", "/tmp/discord.desktop")])
    def test_program(self, programs, start):
        w = PDA()
        w.run_item(w.apps.item(0))
        start.assert_called_once_with("gio", ["launch", "/tmp/discord.desktop"])
