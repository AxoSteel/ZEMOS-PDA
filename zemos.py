#!/usr/bin/python3
import math
import os
import re
import shutil
import sys
from configparser import ConfigParser, Error
from pathlib import Path

from PySide6.QtCore import Qt, QTimer, QDateTime, QUrl, QSettings, QProcess
from PySide6.QtGui import QColor, QPainter, QPen, QDesktopServices
from PySide6.QtWidgets import (
    QFileSystemModel, QApplication, QWidget, QLabel, QPushButton, QComboBox, QVBoxLayout,
    QHBoxLayout, QTabWidget, QTreeView, QLineEdit, QListWidget, QListWidgetItem,
    QMessageBox, QProgressBar, QHeaderView, QStackedWidget
)

from viewer import FileViewer

HOME = Path.home()
THEMES = {
    "Zona": ("#b6d681", "#101710", "#1c281e"),
    "Bursztyn": ("#ffc16b", "#1b1510", "#302419"),
    "Arktyka": ("#84dbea", "#0c171e", "#192c37"),
    "Emisja": ("#ff9282", "#1d1013", "#341d23"),
}


def games(home):
    roots = {home / p for p in (".steam/steam", ".steam/root", ".local/share/Steam",
                                ".var/app/com.valvesoftware.Steam/data/Steam")}
    roots.add(Path(os.getenv("XDG_DATA_HOME", home / ".local/share")) / "Steam")
    for root in list(roots):
        try:
            data = (root / "steamapps/libraryfolders.vdf").read_text(errors="replace")
            roots.update(Path(p) for p in re.findall(r'"path"\s*"([^"]+)"', data))
        except OSError:
            continue
    found = {}
    for root in roots:
        for file in (root / "steamapps").glob("appmanifest_*.acf"):
            try:
                fields = dict(re.findall(r'"(\w+)"\s*"([^"]*)"', file.read_text(errors="replace")))
                appid, name = fields["appid"], fields["name"]
                if appid.isascii() and appid.isdigit() and not name.startswith(
                        ("Steam Linux Runtime", "Proton ", "Steamworks Common")):
                    found[appid] = name
            except (OSError, KeyError):
                continue
    return found


def programs():
    roots = [os.getenv("XDG_DATA_HOME", str(HOME / ".local/share")),
             *os.getenv("XDG_DATA_DIRS", "/usr/local/share:/usr/share").split(":"),
             str(HOME / ".local/share/flatpak/exports/share"), "/var/lib/flatpak/exports/share"]
    seen = set()
    for root in roots:
        if not root:
            continue
        folder = Path(root) / "applications"
        for file in folder.rglob("*.desktop"):
            key = str(file.relative_to(folder)).replace("/", "-")
            if key in seen:
                continue
            seen.add(key)
            parser = ConfigParser(interpolation=None, strict=False)
            try:
                parser.read(file, encoding="utf-8")
                entry = parser["Desktop Entry"]
                if entry.get("Type") != "Application" or any(
                        entry.getboolean(k, False) for k in ("Hidden", "NoDisplay")):
                    continue
                if entry.get("Exec", "").startswith("steam steam://rungameid/"):
                    continue
                yield entry.get("Name[pl]") or entry["Name"], str(file)
            except (Error, KeyError, ValueError, OSError):
                continue


class Radar(QWidget):
    def paintEvent(self, event):
        p = QPainter(self)
        p.setRenderHint(QPainter.Antialiasing)
        p.translate(self.rect().center())
        r = min(self.width(), self.height()) // 2 - 20
        c = QColor(self.color)
        for i in range(60):
            c.setAlpha(25 + i)
            p.setPen(Qt.NoPen)
            p.setBrush(c)
            p.drawPie(-r, -r, 2*r, 2*r, (i-15)*16, 16)
        p.setBrush(Qt.NoBrush)
        for i in range(60):
            c.setAlpha(200 if i % 5 == 0 else 80)
            p.setPen(c)
            p.drawLine(0, r+3, 0, r+(12 if i % 5 == 0 else 7))
            p.rotate(6)
        c.setAlpha(100)
        p.setPen(QPen(c, 1))
        for i in range(1, 5):
            d = r*i//4
            p.drawEllipse(-d, -d, d*2, d*2)
        p.drawLine(-r, 0, r, 0)
        p.drawLine(0, -r, 0, r)
        c.setAlpha(255)
        p.setPen(c)
        p.setBrush(c)
        d = int(r/math.sqrt(2))
        p.drawLine(0, 0, d, -d)
        for x, y in ((.42, -.33), (-.54, .38), (.24, .12), (-.15, -.68)):
            p.drawEllipse(int(x*r)-3, int(y*r)-3, 6, 6)
        p.end()


def button(title, action):
    b = QPushButton(title)
    b.clicked.connect(lambda: action())
    return b


def row(layout, *widgets):
    line = QHBoxLayout()
    layout.addLayout(line)
    for w in widgets:
        line.addWidget(w)


def launch(url):
    if not QDesktopServices.openUrl(url):
        QMessageBox.warning(None, "ZEMOS PDA", "Sprawdź program domyślny dla tego pliku lub adresu.")


class PDA(QWidget):
    def __init__(self):
        super().__init__()
        self.setWindowTitle("ZEMOS PDA")
        self.resize(990, 650)
        self.settings = QSettings("ZEMOS", "PDA")
        outer = QVBoxLayout(self)
        outer.setContentsMargins(24, 20, 24, 20)
        outer.setSpacing(16)
        self.theme = QComboBox()
        self.theme.addItems(THEMES)
        self.theme.setCurrentText(self.settings.value("theme", "Zona"))
        title = QLabel("◈  ZEMOS PDA     /     PDA  01")
        title.setObjectName("brand")
        row(outer, title, QLabel("MOTYW"), self.theme)
        self.tabs = QTabWidget()
        outer.addWidget(self.tabs)
        self.status = QLabel("●  SYSTEM GOTOWY")
        outer.addWidget(self.status)
        desk = self.page("Pulpit")
        self.radar = Radar()
        self.radar.setMinimumSize(310, 310)
        panel = QWidget()
        info = QVBoxLayout(panel)
        info.addStretch()
        self.clock = QLabel()
        self.clock.setObjectName("clock")
        self.date = QLabel()
        self.disk = QLabel()
        self.bar = QProgressBar()
        self.bar.setTextVisible(False)
        self.bar.setFixedHeight(8)
        for w in (QLabel("CZAS LOKALNY   //   PDA-01"), self.clock, self.date, self.disk, self.bar):
            info.addWidget(w)
        info.addStretch()
        row(desk, self.radar, panel)
        row(desk, button("Katalog domowy", lambda: self.go(HOME)),
            button("Otwórz WWW", self.browser), button("Gry Steam", self.steam))
        self.files_page()
        self.web_page()
        self.apps_page()
        self.theme.currentTextChanged.connect(self.style_theme)
        self.style_theme(self.theme.currentText())
        self.timer = QTimer(self)
        self.timer.timeout.connect(self.tick)
        self.timer.start(1000)
        self.tick()

    def page(self, name):
        w = QWidget()
        self.tabs.addTab(w, name)
        layout = QVBoxLayout(w)
        layout.setContentsMargins(18, 18, 18, 18)
        layout.setSpacing(12)
        return layout

    def tick(self):
        now = QDateTime.currentDateTime()
        self.clock.setText(now.toString("HH:mm:ss"))
        self.date.setText(now.toString("dd.MM.yyyy"))
        total, used, free = shutil.disk_usage(HOME)
        self.disk.setText(f"\nDYSK   /   wolne {free/2**30:.1f} GiB")
        self.bar.setValue(int(100*used/total))

    def files_page(self):
        page = self.page("Foldery")
        self.file_stack = QStackedWidget()
        page.addWidget(self.file_stack)
        self.navigator = QWidget()
        self.file_stack.addWidget(self.navigator)
        layout = QVBoxLayout(self.navigator)
        layout.setContentsMargins(0, 0, 0, 0)
        self.path = QLineEdit()
        self.path.returnPressed.connect(lambda: self.go(Path(self.path.text()).expanduser()))
        row(layout, button("Dom", lambda: self.go(HOME)),
            button("↑ Wyżej", lambda: self.go(self.current.parent)), self.path,
            button("Przejdź", lambda: self.path.returnPressed.emit()))
        self.model = QFileSystemModel(self)
        self.model.setReadOnly(True)
        self.tree = QTreeView()
        self.tree.setModel(self.model)
        self.tree.setRootIsDecorated(False)
        self.tree.setItemsExpandable(False)
        self.tree.setSortingEnabled(True)
        self.tree.sortByColumn(0, Qt.AscendingOrder)
        self.tree.header().setSectionResizeMode(0, QHeaderView.Stretch)
        self.tree.header().setStretchLastSection(False)
        self.tree.setColumnWidth(3, 180)
        self.tree.activated.connect(lambda idx: self.go(Path(self.model.filePath(idx))))
        layout.addWidget(self.tree)
        layout.addWidget(QLabel("Dwuklik lub Enter otwiera folder albo plik bezpośrednio w ZEMOS PDA."))
        self.viewer = FileViewer(self.back_to_files, self)
        self.file_stack.addWidget(self.viewer)
        self.go(HOME)
        self.tabs.setCurrentIndex(0)

    def back_to_files(self):
        self.viewer.clear()
        self.file_stack.setCurrentWidget(self.navigator)

    def go(self, path):
        if path.is_file():
            self.tabs.setCurrentIndex(1)
            self.viewer.open(path)
            self.file_stack.setCurrentWidget(self.viewer)
        elif path.is_dir() and os.access(path, os.R_OK | os.X_OK):
            self.back_to_files()
            self.current = path.resolve()
            self.tree.setRootIndex(self.model.setRootPath(str(self.current)))
            self.path.setText(str(self.current))
            self.tabs.setCurrentIndex(1)
        else:
            QMessageBox.warning(self, "Foldery", "Nie znaleziono ścieżki lub brak dostępu.")

    def browser(self):
        launch(QUrl("https://www.google.com/"))

    def web_page(self):
        layout = self.page("Przeglądarka")
        layout.addWidget(button("Otwórz domyślną przeglądarkę", self.browser))
        layout.addWidget(QLabel("ULUBIONE ZAKŁADKI"))
        self.links = QListWidget()
        self.links.itemActivated.connect(self.open_link)
        layout.addWidget(self.links)
        self.name, self.url = QLineEdit(), QLineEdit()
        self.name.setPlaceholderText("Nazwa")
        self.url.setPlaceholderText("https://…")
        self.url.returnPressed.connect(self.add_link)
        row(layout, self.name, self.url, button("+ Dodaj", self.add_link))
        row(layout, button("Otwórz", lambda: self.open_link(self.links.currentItem())),
            button("Usuń", self.remove_link))
        if not self.settings.contains("links"):
            self.settings.setValue("links", {"ArchWiki": "https://wiki.archlinux.org/"})
        self.saved = self.settings.value("links") or {}
        self.refresh_links()

    def refresh_links(self):
        self.links.clear()
        for name, url in sorted(self.saved.items()):
            item = QListWidgetItem(f"★  {name}    /    {url}", self.links)
            item.setData(Qt.UserRole, name)
        self.settings.setValue("links", self.saved)

    def open_link(self, item):
        if item:
            launch(QUrl(self.saved[item.data(Qt.UserRole)]))

    def remove_link(self):
        item = self.links.currentItem()
        if item:
            del self.saved[item.data(Qt.UserRole)]
            self.refresh_links()

    def add_link(self):
        raw = self.url.text().strip()
        url = QUrl(raw if "://" in raw else "https://" + raw)
        name = self.name.text().strip() or url.host()
        if not url.isValid() or url.scheme() not in ("http", "https") or not url.host():
            return QMessageBox.warning(self, "Zakładki", "Podaj prawidłowy adres HTTP lub HTTPS.")
        if name in self.saved:
            return QMessageBox.warning(self, "Zakładki", "Ta nazwa jest już zajęta.")
        self.saved[name] = url.toString()
        self.refresh_links()
        self.name.clear()
        self.url.clear()

    def apps_page(self):
        layout = self.page("Aplikacje")
        self.mode = QComboBox()
        self.mode.addItems(["Programy", "Gry Steam"])
        self.search = QLineEdit()
        self.search.setPlaceholderText("Szukaj po nazwie…")
        row(layout, self.mode, self.search, button("Odśwież", self.reload))
        self.apps = QListWidget()
        layout.addWidget(self.apps)
        self.apps.itemActivated.connect(self.run_item)
        self.mode.currentIndexChanged.connect(self.reload)
        self.search.textChanged.connect(self.filter_apps)
        row(layout, button("Uruchom", lambda: self.run_item(self.apps.currentItem())),
            button("Biblioteka Steam", lambda: launch(QUrl("steam://open/games"))))
        self.reload()

    def steam(self):
        self.tabs.setCurrentIndex(3)
        self.search.clear()
        self.mode.setCurrentIndex(1)

    def reload(self):
        self.apps.clear()
        entries = [(name, "steam://rungameid/"+key) for key, name in games(HOME).items()] \
            if self.mode.currentIndex() else list(programs())
        for name, target in sorted(entries, key=lambda pair: pair[0].casefold()):
            item = QListWidgetItem(name, self.apps)
            item.setData(Qt.UserRole, target)
            item.setToolTip(target)
        self.filter_apps()

    def filter_apps(self):
        count = 0
        for i in range(self.apps.count()):
            item = self.apps.item(i)
            hide = self.search.text().casefold() not in item.text().casefold()
            item.setHidden(hide)
            count += int(not hide)
        self.status.setText(f"●  SYSTEM GOTOWY    /    {self.mode.currentText()}  ·  {count}")

    def run_item(self, item):
        if not item or item.isHidden():
            return
        target = item.data(Qt.UserRole)
        if target.startswith("steam://"):
            launch(QUrl(target))
        else:
            ok, _ = QProcess.startDetached("gio", ["launch", target])
            if not ok:
                QMessageBox.warning(self, "Programy", "Nie udało się uruchomić gio.")

    def closeEvent(self, event):
        self.viewer.clear()
        super().closeEvent(event)

    def style_theme(self, name):
        self.settings.setValue("theme", name)
        a, b, c = THEMES[name]
        self.radar.color = a
        self.radar.update()
        self.setStyleSheet(f"""
            QWidget {{background:{b};color:{a};font:14px monospace}}
            #brand {{font:bold 20px monospace}}
            #clock {{font:bold 52px monospace}}
            QTabWidget::pane,QTreeView,QListWidget,QLineEdit,QPlainTextEdit,QComboBox,QPushButton {{
                border:1px solid {a}80; padding:8px; background:{c}
            }}
            QTabBar::tab,QHeaderView::section {{background:{c};padding:12px 20px;border:0}}
            QTabBar::tab:selected,QPushButton:hover,QProgressBar::chunk,
            QAbstractItemView::item:selected {{background:{a};color:{b}}}
            QAbstractItemView::item {{padding:5px}}
            QProgressBar {{border:0;background:{c}}}
        """.replace(a+"80", "#80"+a[1:]))


def main():
    app = QApplication(sys.argv)
    app.setApplicationName("ZEMOS PDA")
    app.setDesktopFileName("zemos-pda")
    window = PDA()
    if len(sys.argv) > 1:
        window.go(Path(sys.argv[1]).expanduser())
    window.show()
    return app.exec()


if __name__ == "__main__":
    sys.exit(main())
