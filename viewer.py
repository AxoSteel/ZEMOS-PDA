"""Embedded local file viewers. Never dispatch a selected file to the desktop."""
import os
import shutil
import tempfile
from pathlib import Path

from PySide6.QtCore import Qt, QUrl, QProcess, QMimeDatabase, QTimer
from PySide6.QtGui import QImageReader, QPixmap
from PySide6.QtWidgets import (
    QWidget, QVBoxLayout, QHBoxLayout, QLabel, QPushButton, QPlainTextEdit,
    QScrollArea, QSlider, QStackedWidget,
)
from PySide6.QtPdf import QPdfDocument
from PySide6.QtPdfWidgets import QPdfView
from PySide6.QtMultimedia import QAudioOutput, QMediaPlayer
from PySide6.QtMultimediaWidgets import QVideoWidget

TEXT_SUFFIXES = {".txt", ".log", ".md", ".csv", ".json", ".xml", ".ini", ".cfg",
                 ".py", ".sh", ".html", ".css", ".js", ".yaml", ".yml"}
IMAGE_SUFFIXES = {".png", ".jpg", ".jpeg", ".gif", ".bmp", ".webp", ".svg", ".tif", ".tiff"}
AUDIO_SUFFIXES = {".mp3", ".wav", ".ogg", ".flac", ".m4a", ".aac", ".opus"}
VIDEO_SUFFIXES = {".mp4", ".mkv", ".webm", ".mov", ".avi", ".m4v"}
TEXT_LIMIT = 4 * 1024 * 1024

def button(text, fn):
    ctrl = QPushButton(text)
    ctrl.clicked.connect(fn)
    return ctrl

def fmt_time(ms):
    sec = max(0, ms // 1000)
    return f"{sec // 60:02d}:{sec % 60:02d}"


class FileViewer(QWidget):
    """One view inside Foldery: text, image, PDF and local media."""
    def __init__(self, back, parent=None):
        super().__init__(parent)
        self.file = None
        self.kind = None
        self._job = None
        self._temp = None
        self._generation = 0
        layout = QVBoxLayout(self)
        top = QHBoxLayout()
        self.title = QLabel()
        self.title.setWordWrap(True)
        self.title.setTextFormat(Qt.PlainText)
        top.addWidget(button("← Foldery", back))
        top.addWidget(self.title, 1)
        layout.addLayout(top)
        self.stack = QStackedWidget()
        layout.addWidget(self.stack, 1)
        self.message = QLabel()
        self.message.setWordWrap(True)
        self.message.setTextFormat(Qt.PlainText)
        self.message.setAlignment(Qt.AlignCenter)
        self.stack.addWidget(self.message)

        self.text = QPlainTextEdit()
        self.text.setReadOnly(True)
        self.stack.addWidget(self.text)

        self.image = QLabel()
        self.image.setAlignment(Qt.AlignCenter)
        self.image_scroll = QScrollArea()
        self.image_scroll.setWidgetResizable(True)
        self.image_scroll.setWidget(self.image)
        self.stack.addWidget(self.image_scroll)

        self.pdf_page = QWidget()
        pdf_layout = QVBoxLayout(self.pdf_page)
        self.pdf = QPdfDocument(self)
        self.pdf_view = QPdfView()
        self.pdf_view.setDocument(self.pdf)
        self.pdf_view.setPageMode(QPdfView.PageMode.MultiPage)
        self.pdf_view.setZoomMode(QPdfView.ZoomMode.FitInView)
        pdf_layout.addWidget(self.pdf_view, 1)
        nav = QHBoxLayout()
        self.pdf_info = QLabel()
        nav.addWidget(button("−", lambda: self.zoom_pdf(0.8)))
        nav.addWidget(button("+", lambda: self.zoom_pdf(1.25)))
        nav.addWidget(button("Dopasuj", lambda: self.pdf_view.setZoomMode(QPdfView.ZoomMode.FitInView)))
        nav.addStretch()
        nav.addWidget(self.pdf_info)
        pdf_layout.addLayout(nav)
        self.stack.addWidget(self.pdf_page)

        self.media_page = QWidget()
        media_layout = QVBoxLayout(self.media_page)
        self.video = QVideoWidget()
        self.video.setMinimumSize(240, 150)
        self.audio_label = QLabel("♫  ODTWARZACZ AUDIO")
        self.audio_label.setAlignment(Qt.AlignCenter)
        media_layout.addWidget(self.video, 1)
        media_layout.addWidget(self.audio_label, 1)
        self.player = QMediaPlayer(self)
        self.audio = QAudioOutput(self)
        self.audio.setVolume(0.65)
        self.player.setAudioOutput(self.audio)
        self.player.setVideoOutput(self.video)
        self.seek = QSlider(Qt.Horizontal)
        self.seek.setRange(0, 0)
        self.seek.sliderMoved.connect(self.player.setPosition)
        media_layout.addWidget(self.seek)
        controls = QHBoxLayout()
        self.play_button = button("▶ Odtwórz", self.toggle_play)
        controls.addWidget(self.play_button)
        controls.addWidget(button("■ Stop", self.player.stop))
        self.time = QLabel("00:00 / 00:00")
        controls.addWidget(self.time)
        controls.addStretch()
        controls.addWidget(QLabel("Głośność"))
        volume = QSlider(Qt.Horizontal)
        volume.setRange(0, 100)
        volume.setValue(65)
        volume.setMaximumWidth(110)
        volume.valueChanged.connect(lambda value: self.audio.setVolume(value / 100))
        controls.addWidget(volume)
        media_layout.addLayout(controls)
        self.media_status = QLabel()
        self.media_status.setWordWrap(True)
        self.media_status.setTextFormat(Qt.PlainText)
        media_layout.addWidget(self.media_status)
        self.player.positionChanged.connect(self.update_position)
        self.player.durationChanged.connect(self.update_duration)
        self.player.playbackStateChanged.connect(self.update_play_button)
        self.player.errorOccurred.connect(self.media_error)
        self.stack.addWidget(self.media_page)

    def toggle_play(self):
        if self.player.playbackState() == QMediaPlayer.PlaybackState.PlayingState:
            self.player.pause()
        else:
            self.player.play()

    def update_play_button(self, state):
        self.play_button.setText("Ⅱ Pauza" if state == QMediaPlayer.PlaybackState.PlayingState else "▶ Odtwórz")

    def update_position(self, value):
        if not self.seek.isSliderDown():
            self.seek.setValue(value)
        self.time.setText(f"{fmt_time(value)} / {fmt_time(self.player.duration())}")

    def update_duration(self, value):
        self.seek.setRange(0, min(value, 2147483647))
        self.update_position(self.player.position())

    def media_error(self, error, message):
        if self.kind in ("audio", "video"):
            self.media_status.setText("Nie można odtworzyć pliku: " + message)

    def zoom_pdf(self, factor):
        self.pdf_view.setZoomMode(QPdfView.ZoomMode.Custom)
        self.pdf_view.setZoomFactor(max(0.1, min(5.0, self.pdf_view.zoomFactor() * factor)))

    def show_message(self, message):
        self.message.setText(message)
        self.stack.setCurrentWidget(self.message)

    def clear(self):
        self._generation += 1
        self.kind = None
        self.player.stop()
        self.player.setSource(QUrl())
        self.pdf.close()
        if self._job is not None:
            job, temp = self._job, self._temp
            self._job = self._temp = None
            if job.state() != QProcess.ProcessState.NotRunning:
                job.kill()
                job.waitForFinished(1500)
            job.deleteLater()
            if temp is not None:
                temp.cleanup()
        elif self._temp is not None:
            self._temp.cleanup()
            self._temp = None
        self.text.clear()
        self.image.clear()
        self.media_status.clear()
        self.file = None

    def open(self, file):
        self.clear()
        self.file = Path(file).absolute()
        path = self.file
        self.title.setText(path.name)
        ext = path.suffix.lower()
        try:
            if not path.is_file() or not os.access(path, os.R_OK):
                raise OSError("Brak dostępu do pliku.")
            mime = QMimeDatabase().mimeTypeForFile(str(path)).name()
            if ext == ".pdf" or mime == "application/pdf":
                self.kind = "pdf"
                self.load_pdf(path)
            elif ext == ".odg":
                self.kind = "odg"
                self.convert_odg(path)
            elif ext in TEXT_SUFFIXES or mime.startswith("text/"):
                self.kind = "text"
                with path.open("rb") as f:
                    data = f.read(TEXT_LIMIT + 1)
                truncated = len(data) > TEXT_LIMIT
                data = data[:TEXT_LIMIT]
                if data.startswith((b"\xff\xfe", b"\xfe\xff")):
                    text = data.decode("utf-16", errors="replace")
                else:
                    try:
                        text = data.decode("utf-8-sig")
                    except UnicodeError:
                        text = data.decode("cp1250", errors="replace")
                if truncated:
                    text += "\n\n[Podgląd ograniczony do pierwszych 4 MiB.]"
                self.text.setPlainText(text)
                self.stack.setCurrentWidget(self.text)
            elif ext in IMAGE_SUFFIXES or mime.startswith("image/"):
                self.kind = "image"
                image = QImageReader(str(path))
                image.setAutoTransform(True)
                picture = image.read()
                if picture.isNull():
                    self.show_message("Nie można odczytać obrazu: " + image.errorString())
                else:
                    self.image.setPixmap(QPixmap.fromImage(picture))
                    self.stack.setCurrentWidget(self.image_scroll)
            elif ext in AUDIO_SUFFIXES | VIDEO_SUFFIXES or mime.startswith(("audio/", "video/")):
                self.kind = "audio" if ext in AUDIO_SUFFIXES or (mime.startswith("audio/") and ext not in VIDEO_SUFFIXES) else "video"
                self.video.setVisible(self.kind == "video")
                self.audio_label.setVisible(self.kind == "audio")
                self.media_status.setText("Gotowy do odtwarzania.")
                self.stack.setCurrentWidget(self.media_page)
                self.player.setSource(QUrl.fromLocalFile(str(path)))
            else:
                self.kind = "unsupported"
                self.show_message(f"Format nieobsługiwany przez ZEMOS PDA.\n\n{path.name}\n{mime}\n{path.stat().st_size:,} B\n\nNie uruchomiono zewnętrznego programu.")
        except (OSError, ValueError) as error:
            self.show_message("Nie można otworzyć pliku: " + str(error))

    def load_pdf(self, path):
        result = self.pdf.load(str(path))
        if result != QPdfDocument.Error.None_:
            self.show_message(f"Nie można otworzyć dokumentu PDF ({result.name}).")
            return
        self.pdf_view.setZoomMode(QPdfView.ZoomMode.FitInView)
        self.pdf_view.pageNavigator().jump(0, self.pdf_view.pageNavigator().currentLocation())
        self.pdf_info.setText(f"Liczba stron: {self.pdf.pageCount()}")
        self.stack.setCurrentWidget(self.pdf_page)

    def convert_odg(self, path):
        # ODG conversion runs only as a background rendering backend; no LibreOffice window.
        converter = shutil.which("libreoffice") or shutil.which("soffice")
        if converter is None:
            self.show_message("Aby wyświetlić ODG w ZEMOS, zainstaluj pakiet libreoffice-fresh lub libreoffice-still.")
            return
        self._temp = tempfile.TemporaryDirectory(prefix="zemos-odg-")
        tmp = Path(self._temp.name)
        job = QProcess(self)
        self._job = job
        generation = self._generation
        self.show_message("Renderowanie rysunku ODG…")
        job.finished.connect(lambda code, status: self.odg_done(job, generation, code, tmp / (path.stem + ".pdf")))
        job.errorOccurred.connect(lambda _: self.odg_error(job, generation))
        job.start(converter, ["--headless", "--nologo", "--nodefault", "--norestore",
                  "-env:UserInstallation=" + (tmp / "profile").as_uri(),
                  "--convert-to", "pdf:draw_pdf_Export", "--outdir", str(tmp), str(path)])
        QTimer.singleShot(45000, lambda: self.odg_timeout(job, generation))

    def odg_timeout(self, job, generation):
        if self._job is job and generation == self._generation:
            self._job = None
            if job.state() != QProcess.ProcessState.NotRunning:
                job.kill()
                job.waitForFinished(1500)
            job.deleteLater()
            if self._temp is not None:
                self._temp.cleanup()
                self._temp = None
            self.show_message("Przekroczono czas renderowania ODG. Spróbuj ponownie.")

    def odg_error(self, job, generation):
        if self._job is job and generation == self._generation:
            self.show_message("Nie udało się uruchomić renderera ODG.")

    def odg_done(self, job, generation, code, output):
        if self._job is not job or generation != self._generation:
            return
        self._job = None
        job.deleteLater()
        if code == 0 and output.is_file():
            self.load_pdf(output)
        else:
            self.show_message("Nie można wyrenderować rysunku ODG.")
